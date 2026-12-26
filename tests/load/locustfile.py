from locust import HttpUser, task, between


class CloudMartUser(HttpUser):

    wait_time = between(0.1, 0.3)

    @task(8)
    def browse_products(self):
        with self.client.get(
            "/api/products",
            name="GET /api/products",
            timeout=10,
            catch_response=True
        ) as response:

            if response.status_code != 200:
                response.failure(
                    f"HTTP {response.status_code}"
                )
                return

            try:
                products = response.json()

                if isinstance(products, list) and products:
                    response.success()
                else:
                    response.failure("Invalid product catalogue")

            except ValueError:
                response.failure("Invalid JSON response")

    @task(1)
    def visit_homepage(self):
        with self.client.get(
            "/",
            name="GET /",
            timeout=10,
            catch_response=True
        ) as response:

            if response.status_code == 200 and "CloudMart" in response.text:
                response.success()
            else:
                response.failure("Homepage unavailable")

    @task(1)
    def check_orders(self):
        with self.client.get(
            "/api/orders",
            name="GET /api/orders",
            timeout=10,
            catch_response=True
        ) as response:

            if response.status_code == 200:
                response.success()
            else:
                response.failure(
                    f"HTTP {response.status_code}"
                )
