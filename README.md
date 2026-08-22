# Autonomous Market Research Agent

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-🦜🔗-1C3C3C)](https://docs.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent%20Orchestration-1C3C3C)](https://docs.langchain.com/oss/python/langgraph/overview)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status](https://img.shields.io/badge/status-under%20testing-orange)](#status)

An autonomous, self-critiquing research agent that plans, researches, analyzes, and reports on a given market or competitive landscape query, with iterative refinement built in.

The agent runs a plan → research → analyze → critique loop using LangGraph, calling out to tools for live data, and only produces a final report once its own critique step judges the research sufficient.

## Successful Test Run

```
uv run test.py
```

![Test Run](assets/screenshots/Screenshot%20from%202026-08-22%2011-29-26.png)

## Tech Stack

- **Python** — core language
- **LangChain** — LLM orchestration and tool binding
- **LangGraph** — stateful agent graph (plan, research, analyze, critique, replan, report)
- **Tavily** — web search tool
- **Exa** — semantic/neural search tool
- **CrustAPI** — data integration tool
- **Apify** — web scraping and data extraction tool

## LLM Configuration

The LLM provider and model are configured entirely through environment variables, no code changes needed to switch providers. Set the provider, model name, API key, and base URL (if applicable) in your `.env` file, and the agent will pick it up at runtime.

## Status

- Successfully tested the agentic workflow.
- Building UI for better interaction using Streamlit.
- Trying to add attachments from the user.

## Resources

- [Eraser.io](https://app.eraser.io/) — architecture diagramming
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Tool Integrations](https://docs.langchain.com/oss/python/integrations/tools)
- [CrustAPI Docs](https://crustapi.com/docs#integrations)

## License

This project is licensed under the [MIT License](LICENSE).