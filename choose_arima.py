"""Card 4.1 on TRAINING data only (weeks ending 2010-01-08..2019-12-27): ARIMA(p,0,q) with a constant and two annual Fourier
pairs, p, q in 0..2, chosen by AIC. Stationarity of the weekly change is assumed (it is a first difference of stocks); the
ADF and KPSS results are recorded alongside."""
import warnings

import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller, kpss

from natgas.data import load_storage
from natgas.models import fourier

warnings.filterwarnings("ignore")
s = load_storage()
train = s.index[(s.index >= "2010-01-08") & (s.index <= "2019-12-27")]
y = s.loc[train, "d_l48"].to_numpy()
rows = []
for p in range(3):
    for q in range(3):
        r = SARIMAX(y, exog=fourier(train), order=(p, 0, q), trend="c").fit(disp=False, maxiter=500)
        rows.append({"p": p, "q": q, "aic": r.aic, "bic": r.bic, "converged": r.mle_retvals["converged"]})
out = pd.DataFrame(rows).sort_values("aic")
out.to_csv("results/arima_choice.csv", index=False)
print(out.round(1).to_string(index=False))
print("ADF p:", round(adfuller(y, autolag="AIC")[1], 4), " KPSS p:", round(kpss(y, nlags="auto")[1], 4))
