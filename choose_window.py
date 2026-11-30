"""Choose the weather window on TRAINING data only (weeks ending 2010-01-08..2019-12-27): fit the static regression with the
window ending 0, 1 or 2 days before the week-ending Friday, and compare in-sample fit. Same number of parameters, so RMSE
and BIC rank identically. EIA's methodology (stock measured 9:00 a.m. Friday) implies offset 1 a priori."""
import warnings

import numpy as np
import pandas as pd

from natgas.data import load_storage, load_weather
from natgas.info import realized_weekly
from natgas.models import design

warnings.filterwarnings("ignore")
s, w = load_storage(), load_weather()
train = s.index[(s.index >= "2010-01-08") & (s.index <= "2019-12-27")]
y = s.loc[train, "d_l48"].to_numpy()
rows = []
for offset in (0, 1, 2):
    r = realized_weekly(w, train, offset)
    X = design(train, r["hdd"].to_numpy(), r["cdd"].to_numpy())
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ beta
    n, k = X.shape
    rows.append({"offset_days": offset, "window": ["Sat..Fri", "Fri..Thu", "Thu..Wed"][offset], "n": n,
                 "rmse": float(np.sqrt(e @ e / n)), "bic": float(n * np.log(e @ e / n) + k * np.log(n)),
                 "hdd_coef_bcf_per_hdd": float(beta[1] / 100)})
out = pd.DataFrame(rows)
out.to_csv("results/window_choice.csv", index=False)
print(out.round(3).to_string(index=False))
