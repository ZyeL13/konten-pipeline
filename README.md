# konten-pipeline

Character animation engine + content pipeline. The pipeline is a
consumer of the engine; the engine is independent of video format,
narration, and content identity.

- `engine/` deterministic evaluator, asset manifest + validation,
  Canvas playground, tests.
- `assets/` sprite pack (chibi) and avatar pack (bust + mouth/blink).
- `pipeline/` episode rendering on top of the engine.
- `episodes/` episode configs.
- `docs/` research, gap analysis, refactor plan.

Legacy OpenClaw pipeline is preserved on the `legacy` branch.
