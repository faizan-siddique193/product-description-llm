---
description: Run the regression eval against a served model and record results
---
1. Confirm the endpoint in LLM_BASE_URL and the model version string.
2. Run `uv run python -m eval.run --subset 10 --endpoint $LLM_BASE_URL` for a smoke check, or `--full` for all 316 test products (use Kaggle or Colab for the full run, not the daily-quota Space).
3. Compare to eval/baseline.json. Fail if mean num_ground drops below 0.99 or perfect-number rate drops below 0.95.
4. Write results to eval/results/<model_version>.json with the same schema as earlier runs.
5. If the model version changed, update the serving fidelity table in docs/02-architecture.md.
