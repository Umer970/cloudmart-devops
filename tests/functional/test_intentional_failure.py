def test_intentional_pipeline_failure(browser, wait, base_url):
    browser.get(base_url)

    wait.until(lambda driver: "CloudMart" in driver.title)

    assert False, "Intentional failure to demonstrate Jenkins quality gate"
