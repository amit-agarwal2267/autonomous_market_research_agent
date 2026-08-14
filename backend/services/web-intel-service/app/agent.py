from crewai import Agent, Task, Crew, Process
from crewai.project import CrewBase, agent, task, crew
from crewai_tools import SerperDevTool, ScrapeWebsiteTool

from dotenv import load_dotenv
load_dotenv()

@CrewBase
class WebIntelCrew:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def web_intelligence_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["web_intelligence_agent"],
            tools=[SerperDevTool(), ScrapeWebsiteTool()],
        )

    @task
    def web_search_task(self) -> Task:
        return Task(config=self.tasks_config["web_search_task"])

    @task
    def scrape_content_task(self) -> Task:
        return Task(config=self.tasks_config["scrape_content_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
        )