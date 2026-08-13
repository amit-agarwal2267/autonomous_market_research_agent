from crewai import Agent, Task, Crew, Process
from crewai.project import CrewBase, agent, task, crew

from dotenv import load_dotenv
load_dotenv()

@CrewBase
class AnalysisCrew:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def market_analysis_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["market_analysis_agent"],
        )

    @agent
    def data_integrity_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["data_integrity_agent"],
        )

    @task
    def trend_synthesis_task(self) -> Task:
        return Task(config=self.tasks_config["trend_synthesis_task"])

    @task
    def gap_contradiction_task(self) -> Task:
        return Task(config=self.tasks_config["gap_contradiction_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
        )