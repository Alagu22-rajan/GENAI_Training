from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool
from datetime import datetime

# Get today's date dynamically
today = datetime.now().strftime("%B %d, %Y")

print(f"Today's Date: {today}")

# Initialize the web search tool
search = SerperDevTool()


# 1. Create the Researcher Agent
researcher = Agent(
    role="Technology News Researcher",
    goal=(
        "Find today's top 3 technology news stories "
        "from reliable sources."
    ),
    backstory=(
        "You are an experienced technology journalist who "
        "specializes in technology, artificial intelligence "
        "and software news. You carefully check facts, "
        "publication dates and original news sources."
    ),
    tools=[search],
    verbose=True
)


# 2. Create the Writer Agent
writer = Agent(
    role="Technology Newsletter Writer",
    goal=(
        "Convert three technology news stories into a "
        "clear and engaging 5-line newsletter."
    ),
    backstory=(
        "You are an experienced technology content writer "
        "who simplifies complex technology news into short "
        "and easy-to-understand newsletters. You rely only "
        "on the information provided by the researcher "
        "and never introduce unsupported facts."
    ),
    verbose=True
)


# 3. Create the Research Task
find = Task(
    description=(
        f"Today's date is {today}. "
        f"Search the internet for the top 3 technology news "
        f"stories published on {today}. "
        f"Include {today} in your search queries. "
        "Use reliable and reputable news sources. "
        "Ensure each headline and summary is supported "
        "by its corresponding search result. "
        "Do not combine information from different articles. "
        "Copy the exact source URL from the search results. "
        "Check the publication date of each article. "
        "Exclude outdated news and duplicate stories. "
        "If a story's publication date or content cannot "
        "be verified, discard it and search for another story. "
        "Never invent headlines, facts, dates or URLs. "
        "If fewer than three supported stories are available, "
        "clearly report the shortage instead of inventing news."
    ),
    expected_output=(
        "Exactly 3 supported technology news stories "
        "when available. Each story must include:\n"
        "1. Headline\n"
        "2. Short summary\n"
        "3. Publication date\n"
        "4. Original source URL"
    ),
    agent=researcher
)


# 4. Create the Writing Task
write = Task(
    description=(
        "Using only the research results provided, create "
        "a short and engaging technology newsletter. "
        "Do not add outside information or unsupported facts. "
        "Preserve the original meaning of each news story. "
        "Keep each news story concise and on a single line. "
        "If a story is unavailable, mark its line as "
        "'No verified story available'. "
        "Do not include introductions or additional comments."
    ),
    expected_output=(
        "Exactly 5 lines with no additional text or blank lines.\n"
        "Line 1: Tech in 5 Lines\n"
        "Line 2: 1. First news story in one sentence\n"
        "Line 3: 2. Second news story in one sentence\n"
        "Line 4: 3. Third news story in one sentence\n"
        "Line 5: Why it matters: Explain the overall "
        "impact in one sentence."
    ),
    agent=writer,
    context=[find]
)


# 5. Create the Crew
crew = Crew(
    agents=[researcher, writer],
    tasks=[find, write],
    process=Process.sequential,
    verbose=True
)


# 6. Execute the Crew
print(crew.kickoff())