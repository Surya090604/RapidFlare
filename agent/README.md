# Agent setup (about 2 minutes)

1. Create a Claude Project, for example "NVIDIA Marketplace Agent".
2. **Instructions:** paste in the contents of `system_prompt.md`.
3. **Knowledge:** add `output/catalog_agent.md` (upload it, or use Add text content and paste it). The pipeline generates it from the same data as the Excel catalog.
4. Ask questions in a new chat. `demo_queries.md` has the 5 demo queries and the agent's live answers.

The agent stays on a general-purpose LLM, and all domain grounding comes from the catalog. In production it would call a filter/compare tool over the typed catalog instead of reading it in context.
