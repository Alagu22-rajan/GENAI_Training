from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load the API key
load_dotenv()

# Initialize the AI model
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

# Create a simple prompt
prompt = """
Role:
Act as a healthy meal planning assistant.

Task:
Generate exactly 5 different healthy breakfast ideas.

Context:
- Focus on South Indian breakfast options.
- Include a source of protein and dietary fibre in each meal.
- Prefer whole grains, vegetables and pulses.
- Avoid deep-fried foods and added sugar.

Few-shot Example:
1. Vegetable oats upma with peanuts

Response Format:
- Generate exactly 5 breakfast ideas.
- Number them from 1 to 5.
- Write each breakfast idea on a single line.
- Provide only the breakfast names.
- No introduction or conclusion.
- No preparation instructions.
- No markdown formatting or bold text.
- No blank lines between items.
"""

# Send the prompt to the model
reply = llm.invoke(prompt)

# Print the complete response
print(reply.content)