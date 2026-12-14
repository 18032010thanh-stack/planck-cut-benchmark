# Direct per-render planning — prepared, not dispatched

The current normal workflow queues a plan job and then queues its render matrix. Some plan and native jobs have waited tens of minutes even while other native jobs complete. This is an observed queue delay, not proof of a global GitHub outage.

For the next meaningful production batch, `infra/generate_direct_workflow.py` can generate a static render matrix from `car_references/direct_render_request.json`. Each renderer runs the same immutable planner at the same checked-out commit before preparing assets and executing the unchanged native render job. There is no separate plan-runner dependency. This saves one queue admission; it cannot guarantee when GitHub assigns any runner.

`infra/direct_plan.py` binds the request SHA, complete validated matrix, actual workflow strategy, selected job and timeout before producing the ordinary plan. The same native renderer, asset hash checks, pinned Noble container and Blender build, native save/reopen checks, and runtime-to-result binding remain. Each job uploads its identical plan under a unique artifact name to avoid upload collisions. Quality settings come only from the explicit request.

Root generated a temporary four-job workflow from the current N request and parsed its YAML. It contains one matrix job with no predecessor; the trigger is the separate direct request path; all four IDs/timeouts equal the ordinary planner. The bootstrap, selected asset preparation, native-render invocation and after-render binding steps remain structurally identical. Both new Python files parse successfully. No direct workflow or direct request has been published or launched yet, and no separate transport-only render is planned.

The ordinary `render_request.json` and main workflow remain unchanged. A future direct production request must not duplicate a live ordinary batch. This preparation does not grant any visual/motion acceptance.
