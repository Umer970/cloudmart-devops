import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_service(service_name):
    module_name = f"cloudmart_{service_name}"
    module_path = ROOT / "services" / service_name / "app.py"

    spec = importlib.util.spec_from_file_location(
        module_name, module_path
    )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    module.app.config.update(TESTING=True)

    return module


@pytest.fixture(scope="session")
def frontend_module():
    return load_service("frontend")


@pytest.fixture(scope="session")
def product_module():
    return load_service("product")


@pytest.fixture(scope="session")
def order_module():
    return load_service("order")
