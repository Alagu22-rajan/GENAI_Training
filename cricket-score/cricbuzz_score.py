
from playwright.sync_api import sync_playwright
from playwright.sync_api import TimeoutError, Error

with sync_playwright() as p:

    # Launch browser
    browser = p.chromium.launch(
        headless=False,
        args=["--disable-gpu"]
    )

    # Create page with viewport size
    page = browser.new_page(
        viewport={"width": 1280, "height": 720}
    )

    try:
        # Open Cricbuzz
        page.goto(
            "https://www.cricbuzz.com/",
            wait_until="domcontentloaded"
        )

        # Identify match element
        score = page.locator(
            'a[href^="/live-cricket-scores/"]'
        ).first

        # Wait for score
        score.wait_for(
            state="visible",
            timeout=30000
        )

        # Print score
        print("------ CRICKET SCORE ------")
        print(score.inner_text())
        print("---------------------------")

        # Bring browser to foreground
        page.bring_to_front()

        # Capture screenshot
        page.screenshot(
            path="score.png",
            full_page=True,
            timeout=60000
        )

        print("Screenshot saved successfully")

    except TimeoutError:
        print("Operation timed out")

    except Error as e:
        print("Playwright error:", e)

    finally:
        browser.close()
