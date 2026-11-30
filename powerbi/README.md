# Power BI dashboard (Mark K, `feature/powerbi-video`)

`forecast_dashboard.pbix` has two pages:

- **Baseline: 63-day forecast**: JPM closes for the last 12 months, the 63-day forecast line, and the 10% and 90% range as dashed grey lines.
- **Intermediate: models vs naive**: the 63-day price path from naive, ARMAX, Ridge and gradient boosting; a table of the forecast values by day; the error metrics table from `metrics.csv` (naive row first).

## Where the data comes from

All four files are read from one folder, set by the `DataFolder` parameter:

| File | Columns Power BI expects |
|---|---|
| `actual_last_year.csv` | date, close |
| `forecast_basic.csv` | date, forecast, lower, upper |
| `forecast_intermediate.csv` | date, naive, armax, ridge, gbm, lower, upper |
| `metrics.csv` | Model, RMSE (price), MAE (price), Directional accuracy, DM p-value, Verdict vs naive (other columns are ignored) |

Dates must be `YYYY-MM-DD`. Extra columns are fine; a missing or renamed column breaks the refresh.

Right now `DataFolder` points to `powerbi/placeholder_data/`. Those files come from `make_placeholder_data.py`: real JPM closes and real model predictions, but the forecast paths are a simple average-return projection and the ARMAX/Ridge/GBM metrics rows are marked PLACEHOLDER (no DM test). **Don't present them as results.**

## Swapping in the real files (once Bakhita's CSVs are in `data/`)

1. Open `forecast_dashboard.pbix`.
2. Home > Transform data > **Edit parameters**. Set `DataFolder` to
   `C:\Users\markk\Desktop\TmeSeriesForecastingandNeuralNetworks-c5\data\` (keep the trailing `\`). Click OK.
3. Click **Apply changes**, then **Refresh**.
4. Check: the metrics table shows Justin's DM p-values and no "PLACEHOLDER" rows; the forecast starts the trading day after the last actual close.
5. Save.

If the refresh fails, the error names the missing column. Compare the file with the table above.

Note: the `data/forecast_basic.csv` there today is the old Notebook 7 export (`horizon_days, forecast_close, lower_10, upper_90, ...`), not the work-plan format. Bakhita's version must use `date, forecast, lower, upper`.

Re-make the placeholders (standard library only): `python powerbi/make_placeholder_data.py`
