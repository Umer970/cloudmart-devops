from uuid import uuid4

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC


def open_store(browser, wait, base_url):
    browser.get(base_url)

    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "#products .card")
        )
    )


def get_stock(browser, product_id):
    products = browser.execute_async_script("""
        const done = arguments[arguments.length - 1];

        fetch('/api/products')
            .then(response => response.json())
            .then(data => done(data))
            .catch(() => done([]));
    """)

    for product in products:
        if product["id"] == product_id:
            return product["stock"]

    raise AssertionError("Product not found")


def place_order(browser, wait, customer, product_id, quantity):
    customer_input = browser.find_element(By.ID, "customer")
    customer_input.clear()
    customer_input.send_keys(customer)

    Select(
        browser.find_element(By.ID, "product")
    ).select_by_value(str(product_id))

    quantity_input = browser.find_element(By.ID, "quantity")
    quantity_input.clear()
    quantity_input.send_keys(str(quantity))

    browser.find_element(By.ID, "submit-order").click()


def wait_for_success(wait):
    wait.until(
        EC.text_to_be_present_in_element(
            (By.ID, "message"),
            "Order created successfully"
        )
    )


def test_homepage_loads(browser, wait, base_url):
    open_store(browser, wait, base_url)

    assert "CloudMart" in browser.title
    assert "CloudMart" in browser.find_element(
        By.TAG_NAME, "h1"
    ).text


def test_product_catalogue(browser, wait, base_url):
    open_store(browser, wait, base_url)

    products = browser.find_elements(
        By.CSS_SELECTOR, "#products .card"
    )

    assert len(products) == 5

    catalogue = browser.find_element(
        By.ID, "products"
    ).text

    for name in [
        "Laptop",
        "Keyboard",
        "Mouse",
        "Monitor",
        "Headphones"
    ]:
        assert name in catalogue


def test_service_connectivity(browser, wait, base_url):
    open_store(browser, wait, base_url)

    wait.until(
        EC.text_to_be_present_in_element(
            (By.ID, "status"),
            "Frontend, Product and Order services responding"
        )
    )


def test_place_valid_order(browser, wait, base_url):
    open_store(browser, wait, base_url)

    customer = f"Selenium-{uuid4().hex[:8]}"

    place_order(browser, wait, customer, 2, 1)

    wait_for_success(wait)

    assert "Order created successfully" in browser.find_element(
        By.ID, "message"
    ).text


def test_order_history(browser, wait, base_url):
    open_store(browser, wait, base_url)

    customer = f"History-{uuid4().hex[:8]}"

    place_order(browser, wait, customer, 2, 1)

    wait_for_success(wait)

    wait.until(
        EC.text_to_be_present_in_element(
            (By.ID, "orders"),
            customer
        )
    )

    rows = browser.find_elements(
        By.CSS_SELECTOR, "#orders tr"
    )

    matching_rows = [
        row.text for row in rows
        if customer in row.text
    ]

    assert matching_rows
    assert "Keyboard" in matching_rows[0]


def test_inventory_reduction(browser, wait, base_url):
    open_store(browser, wait, base_url)

    initial_stock = get_stock(browser, 3)

    customer = f"Inventory-{uuid4().hex[:8]}"

    place_order(browser, wait, customer, 3, 2)

    wait_for_success(wait)

    wait.until(
        lambda driver:
        get_stock(driver, 3) == initial_stock - 2
    )

    assert get_stock(browser, 3) == initial_stock - 2


def test_insufficient_stock(browser, wait, base_url):
    open_store(browser, wait, base_url)

    initial_stock = get_stock(browser, 1)

    customer = f"Invalid-{uuid4().hex[:8]}"

    place_order(
        browser,
        wait,
        customer,
        1,
        initial_stock + 100
    )

    wait.until(
        EC.text_to_be_present_in_element(
            (By.ID, "message"),
            "Insufficient stock"
        )
    )

    assert get_stock(browser, 1) == initial_stock

    assert customer not in browser.find_element(
        By.ID, "orders"
    ).text
