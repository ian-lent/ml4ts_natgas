"""Forecasters of the weekly L48 net change in working gas (Bcf). Each is fit on weeks that ended at or before the origin's
last reported week and forecasts a target week from that week's calendar position and its weather (from an information
set, natgas.info).

Baselines
  persistence   the last reported change
  snaive        the change in the reported week ending nearest the same calendar date one year earlier
  avg5          the mean change in the reported weeks ending nearest the same calendar date in each of the previous five
                years (the industry's "five-year average" benchmark; same_date_history)
  avg5_52       the same with 52-week steps (the preliminary version; it drifts ~1.25 days a year, kept only for disclosure)
  arima_fourier ARIMA(p,0,q) errors on a constant and two annual Fourier pairs, no weather (Card 4.1; seasonal period 52 is
                handled by Fourier terms, the standard choice for weekly data). Order chosen by AIC on training data only.
  ols_ar1       the static weather regression plus a one-week residual correction: forecast = x'b + phi^h * last residual,
                phi from the training residuals (the error-correcting baseline the Card 7.7 audit found missing)
Models
  ols           static regression on [1, HDD, CDD, two annual Fourier pairs]
  ols_nl        the same plus HDD^2, HDD x winter (Nov-Mar) and CDD^2: a static nonlinear weather response
  tvp_nl        the TVP model on the nonlinear design
  tvp           the novel candidate: the same regression with random-walk coefficients on the intercept, HDD and CDD (a
                linear state-space model with inputs, Ch. 5-6), so weather sensitivity and the supply-demand baseline can
                drift as production, LNG exports and power burn change; Fourier terms are constant states. Variances are
                estimated by maximum likelihood (prediction-error decomposition) at each refit; states are filtered weekly.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

N_HARMONICS = 2
SCALE = 100.0  # degree days are divided by 100 so the coefficients are well conditioned
TVP_STATES = 3  # intercept, HDD, CDD drift; the rest are constant


WINTER_MONTHS = (11, 12, 1, 2, 3)


def fourier(week_end: pd.DatetimeIndex) -> np.ndarray:
    doy = week_end.dayofyear.to_numpy() / 365.25 * 2 * np.pi
    return np.column_stack([f(k * doy) for k in range(1, N_HARMONICS + 1) for f in (np.sin, np.cos)])


def design(week_end: pd.DatetimeIndex, hdd: np.ndarray, cdd: np.ndarray, nonlinear: bool = False) -> np.ndarray:
    """Columns: 1, HDD, CDD (the TVP_STATES drifting ones), Fourier pairs, then for the nonlinear design HDD^2, HDD x winter,
    CDD^2 (degree days scaled by 1/100)."""
    h, c = np.asarray(hdd, dtype=float) / SCALE, np.asarray(cdd, dtype=float) / SCALE
    cols = [np.ones(len(week_end))[:, None], h[:, None], c[:, None], fourier(week_end)]
    if nonlinear:
        winter = np.isin(week_end.month, WINTER_MONTHS).astype(float)
        cols.append(np.column_stack([h ** 2, h * winter, c ** 2]))
    return np.hstack(cols)


def same_date_history(y: pd.Series, target: pd.Timestamp, years: int) -> list[float]:
    """The change in the reported week ending nearest the same calendar date (Feb 29 -> Feb 28) in each of the previous
    `years` years: every year has a Friday within 3 days of any date, so the match is exact to the week."""
    vals = []
    for k in range(1, years + 1):
        day = 28 if (target.month, target.day) == (2, 29) else target.day
        anchor = pd.Timestamp(year=target.year - k, month=target.month, day=day)
        near = y.index[(y.index >= anchor - pd.Timedelta(days=3)) & (y.index <= anchor + pd.Timedelta(days=3))]
        if len(near) != 1:
            raise ValueError(f"expected one reported week within 3 days of {anchor.date()}, found {len(near)}")
        vals.append(float(y[near[0]]))
    return vals


def same_week_history(y: pd.Series, target: pd.Timestamp, years: int) -> list[float]:
    vals = []
    for k in range(1, years + 1):
        t = target - pd.Timedelta(weeks=52 * k)
        if t not in y.index:
            raise ValueError(f"no reported week at {t.date()} for the {years}-year baseline")
        vals.append(float(y[t]))
    return vals


class OLS:
    name = "ols"
    nonlinear = False

    def fit(self, X: np.ndarray, y: np.ndarray) -> "OLS":
        self.beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ self.beta
        self.sigma = float(np.sqrt(resid @ resid / (len(y) - X.shape[1])))
        return self

    def update(self, X: np.ndarray, y: np.ndarray) -> None:
        """Static between refits: weekly data do not move the coefficients."""

    def predict(self, x: np.ndarray, h: int) -> tuple[float, float]:
        return float(x @ self.beta), self.sigma


def kalman(X: np.ndarray, y: np.ndarray, q: np.ndarray, r: float, burn: int):
    """Random-walk-coefficient regression. Returns the log likelihood (after `burn` diffuse steps), the filtered state
    and covariance after the last observation. Each step scores the one-step prediction BEFORE correcting with y_t."""
    n, k = X.shape
    b = np.zeros(k)
    P = np.eye(k) * 1e6
    Q = np.diag(q)
    ll = 0.0
    for t in range(n):
        P = P + Q
        x = X[t]
        f = x @ P @ x + r
        e = y[t] - x @ b
        if t >= burn:
            ll += -0.5 * (np.log(2 * np.pi * f) + e * e / f)
        K = P @ x / f
        b = b + K * e
        P = P - np.outer(K, x @ P)
    return ll, b, P


class TVP:
    name = "tvp"
    nonlinear = False
    drift_states = TVP_STATES

    def fit(self, X: np.ndarray, y: np.ndarray) -> "TVP":
        k = X.shape[1]
        burn = k + 1

        def nll(theta):
            q = np.zeros(k)
            q[:self.drift_states] = np.exp(theta[1:])
            return -kalman(X, y, q, np.exp(theta[0]), burn)[0]

        start = np.r_[np.log(np.var(y) / 4), np.zeros(self.drift_states)]
        best = None
        self.starts = []
        for shift in (0.0, -4.0, 4.0):  # several optimizer starts (Card 5.1)
            res = minimize(nll, start + np.r_[0.0, [shift] * self.drift_states], method="Nelder-Mead",
                           options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-4})
            self.starts.append({"start_shift": shift, "nll": float(res.fun), "theta": res.x.tolist(), "success": bool(res.success)})
            if best is None or res.fun < best.fun:
                best = res
        self.opt = best
        self.r = float(np.exp(best.x[0]))
        self.q = np.zeros(k)
        self.q[:self.drift_states] = np.exp(best.x[1:])
        _, self.b, self.P = kalman(X, y, self.q, self.r, burn)
        return self

    def update(self, X: np.ndarray, y: np.ndarray) -> None:
        """Filter newly reported weeks with the frozen variances (state updating, not parameter refitting)."""
        Q = np.diag(self.q)
        for x, yt in zip(X, y):
            self.P = self.P + Q
            f = x @ self.P @ x + self.r
            K = self.P @ x / f
            self.b = self.b + K * (yt - x @ self.b)
            self.P = self.P - np.outer(K, x @ self.P)

    def predict(self, x: np.ndarray, h: int) -> tuple[float, float]:
        P = self.P + h * np.diag(self.q)
        return float(x @ self.b), float(np.sqrt(x @ P @ x + self.r))


class OLSNL(OLS):
    name = "ols_nl"
    nonlinear = True


class TVPNL(TVP):
    name = "tvp_nl"
    nonlinear = True


class OLSAR1(OLS):
    """Static regression plus an AR(1) correction from the last reported week's residual (realized weather, known at the
    origin because that week ended before it)."""
    name = "ols_ar1"

    def fit(self, X: np.ndarray, y: np.ndarray) -> "OLSAR1":
        super().fit(X, y)
        e = y - X @ self.beta
        self.phi = float(e[1:] @ e[:-1] / (e[:-1] @ e[:-1]))
        u = e[1:] - self.phi * e[:-1]
        self.sigma_u = float(np.sqrt(u @ u / (len(u) - 1)))
        self.last_resid = float(e[-1])
        return self

    def update(self, X: np.ndarray, y: np.ndarray) -> None:
        if len(y):
            self.last_resid = float(y[-1] - X[-1] @ self.beta)

    def predict(self, x: np.ndarray, h: int) -> tuple[float, float]:
        var = self.sigma_u ** 2 * sum(self.phi ** (2 * j) for j in range(h))
        return float(x @ self.beta + self.phi ** h * self.last_resid), float(np.sqrt(var))


class OLSNLAR1(OLSAR1):
    """POST-TEST comparator (contract Amendment 2): the nonlinear design with the one-week residual correction. Not a
    candidate; scored only in posthoc/ and on the prospective holdout."""
    name = "ols_nl_ar1"
    nonlinear = True


class TVPNLInt(TVP):
    """POST-TEST comparator (contract Amendment 2): the nonlinear design with only the intercept drifting. Not a candidate."""
    name = "tvp_nl_int"
    nonlinear = True
    drift_states = 1


class ARIMAFourier:
    """Univariate baseline: no weather. Parameters refit at each refit; between refits the fitted parameters are applied to
    the longer history (state update only)."""
    name = "arima_fourier"

    def fit(self, weeks: pd.DatetimeIndex, y: np.ndarray) -> "ARIMAFourier":
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        self.res = SARIMAX(y, exog=fourier(weeks), order=ARIMA_ORDER, trend="c").fit(disp=False, maxiter=500)
        self.converged = bool(self.res.mle_retvals["converged"])
        return self

    def predict_path(self, weeks: pd.DatetimeIndex, y: np.ndarray, target: pd.Timestamp, h: int) -> tuple[float, float]:
        res = self.res.apply(y, exog=fourier(weeks))
        future = pd.DatetimeIndex([weeks[-1] + pd.Timedelta(weeks=j) for j in range(1, h + 1)])
        if future[-1] != target:
            raise ValueError("ARIMA path does not end at the target week")
        fc = res.get_forecast(steps=h, exog=fourier(future))
        return float(fc.predicted_mean[-1]), float(np.sqrt(fc.var_pred_mean[-1]))


ARIMA_ORDER = (1, 0, 2)  # choose_arima.py: lowest training AIC (results/arima_choice.csv)
