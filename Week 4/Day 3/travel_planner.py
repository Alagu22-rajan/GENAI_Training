from crewai import Agent, Task, Crew

# Get city name from the user
city = input("Which city? ")

# Create the Travel Planner Agent
planner = Agent(
    role="You are an experienced travel planner.",
    goal="Recommend the three best places to visit in the given city.",
    backstory=(
        "You are a professional travel guide who helps first-time "
        "visitors discover popular attractions and local highlights. "
        "You provide simple and practical travel suggestions."
    ),
    verbose=True
)

# Create the travel planning task
task = Task(
    description="Suggest exactly 3 places to visit in {city}.",
    expected_output=(
        "A numbered list of exactly 3 places. "
        "Each place should include its name, a short description "
        "and one practical travel tip."
    ),
    agent=planner
)

# Create the Crew
crew = Crew(
    agents=[planner],
    tasks=[task]
)

# Execute the Crew and print the result
print(crew.kickoff(inputs={"city": city}))