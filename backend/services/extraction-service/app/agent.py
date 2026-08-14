from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task

from .tools import PDFExtractionTool, FinancialAPITool, WebContentExtractionTool

from dotenv import load_dotenv
load_dotenv()

@CrewBase
class DataExtractionCrew():
    """Data Extraction Crew"""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def data_extraction_agent(self) -> Agent:
        return Agent(
            config=self.agents_config['data_extraction_agent'],
            tools=[PDFExtractionTool(), FinancialAPITool(), WebContentExtractionTool()]
        )

    @task
    def pdf_extraction_task(self) -> Task:
        return Task(config=self.tasks_config["pdf_extraction_task"])

    @task
    def financial_data_task(self) -> Task:
        return Task(config=self.tasks_config["financial_data_task"])

    @task
    def web_content_extraction_task(self) -> Task:
        return Task(config=self.tasks_config["web_content_extraction_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
        )