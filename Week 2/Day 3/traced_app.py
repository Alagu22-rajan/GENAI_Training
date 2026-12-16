from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(model="gpt-5.4-mini")

prompts = [
    "What is regression testing? Answer in one sentence.",
    "Give three reasons to automate regression tests.",
    "Write five regression test cases for a shopping cart."
]

for number, prompt in enumerate(prompts, start=1):
    print(f"\nRun {number}: {prompt}")

    response = llm.invoke(prompt)

    print("Answer:", response.content)