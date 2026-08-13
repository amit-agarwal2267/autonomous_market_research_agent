from crewai import Agent, Task, Crew, Process
from crewai.project import CrewBase, agent, task, crew
from .tools import ReportFormatterTool, CitationTrackerTool

from dotenv import load_dotenv
load_dotenv()

@CrewBase
class ReportCrew:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def report_writer_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["report_writer_agent"],
            tools=[ReportFormatterTool()],
        )

    @agent
    def qa_critic_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["qa_critic_agent"],
            tools=[CitationTrackerTool()],
        )

    @task
    def report_compilation_task(self) -> Task:
        return Task(config=self.tasks_config["report_compilation_task"])

    @task
    def report_review_task(self) -> Task:
        return Task(config=self.tasks_config["report_review_task"])

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
        )