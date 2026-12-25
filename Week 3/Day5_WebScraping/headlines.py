import requests
from bs4 import BeautifulSoup

# BBC News website
URL = "https://www.bbc.com/news"

# Request headers
headers = {
    "User-Agent": "Mozilla/5.0"
}

try:
    # Fetch the webpage
    response = requests.get(URL, headers=headers, timeout=10)

    # Validate HTTP status code
    if response.status_code == 200:

        # Parse HTML content
        soup = BeautifulSoup(response.content, "html.parser")

        # Find all headline elements
        headlines = soup.select('h2[data-testid="card-headline"]')

        # Store unique headlines
        unique_headlines = []

        for headline in headlines:

            # Extract and clean text
            text = " ".join(headline.get_text(" ", strip=True).split())

            # Skip empty and duplicate headlines
            if text and text not in unique_headlines:
                unique_headlines.append(text)

            # Stop after collecting five unique headlines
            if len(unique_headlines) == 5:
                break

        # Print numbered headlines
        for index, title in enumerate(unique_headlines, start=1):
            print(f"{index}. {title}")

        # Handle insufficient headlines
        if len(unique_headlines) < 5:
            print(f"Only {len(unique_headlines)} unique headlines found.")

    else:
        print(f"Failed to fetch website. Status code: {response.status_code}")

except requests.exceptions.Timeout:
    print("Request timed out. Please try again.")

except requests.exceptions.ConnectionError:
    print("Connection failed. Check your internet connection.")

except requests.exceptions.RequestException as error:
    print("Request failed:", error)