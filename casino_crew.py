import os
import logging
from crewai import Agent, Task, Crew, LLM
from dotenv import load_dotenv
from typing import Type, List
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from crewai_tools import SerperDevTool

# Load environment variables
load_dotenv()

# Initialize Azure OpenAI
# Initialize LLM
llm = LLM(
    model="gemini/gemini-2.0-flash",  # Using gemini-pro, adjust if needed
    api_key=os.getenv("GEMINI_API_KEY"),
    # You can add other llm configurations here, e.g., temperature
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

# Custom Tool for Player Analysis
class PlayerAnalysisInput(BaseModel):
    """Schema for Player Analysis Tool."""
    player_id: str = Field(..., description="The player ID to analyze.")
    timeframe: str = Field("24h", description="Timeframe for analysis.")

class PlayerAnalysisTool(BaseTool):
    name: str = "Player Analysis Tool"
    description: str = "Analyzes player behavior and gambling patterns."
    args_schema: Type[BaseModel] = PlayerAnalysisInput

    def _run(self, player_id: str, timeframe: str = "24h") -> str:
        try:
            # Implement your player analysis logic here
            return f"✅ Analysis completed for player {player_id} over {timeframe}"
        except Exception as e:
            return f"❌ Error analyzing player: {e}"

# Initialize tools
player_analysis_tool = PlayerAnalysisTool()

# Define Agents
behavior_analyst = Agent(
    role="Behavior Analyst",
    goal="Analyze player behavior patterns and identify potential risks or opportunities",
    backstory=(
        "Expert in player psychology and behavior analysis with years of experience in "
        "identifying gambling patterns and predicting player actions. Specializes in "
        "early detection of both problem gambling and VIP potential."
    ),
    tools=[player_analysis_tool, SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm
)

risk_monitor = Agent(
    role="Risk Monitor",
    goal="Monitor and manage gambling risks, ensuring responsible gaming compliance",
    backstory=(
        "Specialized in responsible gambling practices with extensive experience in "
        "risk assessment and intervention strategies. Expert in regulatory compliance "
        "and player protection protocols."
    ),
    tools=[SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm
)

engagement_manager = Agent(
    role="Engagement Manager",
    goal="Optimize player engagement while maintaining responsible gaming standards",
    backstory=(
        "Expert in player retention and engagement strategies, with a focus on "
        "creating personalized experiences that balance entertainment value with "
        "responsible gaming principles."
    ),
    tools=[SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm
)

intervention_specialist = Agent(
    role="Intervention Specialist",
    goal="Implement timely interventions for at-risk players and manage support services",
    backstory=(
        "Specialized in crisis intervention and player support, with extensive "
        "experience in handling sensitive situations and providing appropriate "
        "resources for problem gambling."
    ),
    tools=[SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm
)

# Define Tasks
behavior_analysis_task = Task(
    description="Analyze player behavior patterns and generate risk profiles",
    agent=behavior_analyst,
    expected_output="Detailed analysis of player behavior patterns with risk assessments",
    tools=[player_analysis_tool]
)

risk_monitoring_task = Task(
    description="Monitor real-time gambling activities and identify potential risks",
    agent=risk_monitor,
    expected_output="Risk assessment report with identified concerns and recommendations",
    context=[behavior_analysis_task]
)

engagement_optimization_task = Task(
    description="Develop personalized engagement strategies within responsible gaming limits",
    agent=engagement_manager,
    expected_output="Engagement strategy recommendations with responsible gaming considerations",
    context=[behavior_analysis_task, risk_monitoring_task]
)

intervention_task = Task(
    description="Implement interventions for identified at-risk players",
    agent=intervention_specialist,
    expected_output="Intervention action report with support service recommendations",
    context=[risk_monitoring_task, engagement_optimization_task]
)

# Assemble Crew
casino_crew = Crew(
    agents=[behavior_analyst, risk_monitor, engagement_manager, intervention_specialist],
    tasks=[behavior_analysis_task, risk_monitoring_task, engagement_optimization_task, intervention_task],
    verbose=True
)

# Execute the Crew workflow
if __name__ == "__main__":
    player_id = input("Enter player ID to analyze: ")
    result = casino_crew.kickoff(inputs={"player_id": player_id})
    print(result)