import json
from pathlib import Path

DS = {
    "type": "prometheus",
    "uid": "prometheus"
}

NS = 'namespace="devops-lab"'

panels = []

def panel(pid, title, query, x, y, w, h,
          unit="short", kind="timeseries",
          legend="{{service}}", decimals=2):

    queries = query if isinstance(query, list) else [query]
    legends = legend if isinstance(legend, list) else [legend]

    targets = []

    for i, expr in enumerate(queries):
        targets.append({
            "refId": chr(65 + i),
            "datasource": DS,
            "expr": expr,
            "legendFormat": legends[min(i, len(legends)-1)],
            "range": kind != "stat",
            "instant": kind == "stat"
        })

    p = {
        "id": pid,
        "title": title,
        "type": kind,
        "datasource": DS,
        "gridPos": {
            "x": x,
            "y": y,
            "w": w,
            "h": h
        },
        "targets": targets,
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "decimals": decimals,
                "color": {
                    "mode": "palette-classic"
                }
            },
            "overrides": []
        },
        "options": {}
    }

    if kind == "stat":
        p["options"] = {
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "values": False
            },
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "auto"
        }
    else:
        p["fieldConfig"]["defaults"]["custom"] = {
            "drawStyle": "line",
            "lineWidth": 2,
            "fillOpacity": 12,
            "showPoints": "never",
            "spanNulls": False
        }

        p["options"] = {
            "legend": {
                "displayMode": "table",
                "placement": "bottom",
                "calcs": ["lastNotNull", "max"]
            },
            "tooltip": {
                "mode": "multi",
                "sort": "desc"
            }
        }

    panels.append(p)


# ===== SUMMARY PANELS =====

panel(
    1, "Healthy Application Targets",
    f'sum(up{{{NS}}})',
    0, 0, 6, 4,
    kind="stat", decimals=0
)

panel(
    2, "Available Deployment Replicas",
    f'sum(kube_deployment_status_replicas_available{{{NS}}})',
    6, 0, 6, 4,
    kind="stat", decimals=0
)

panel(
    3, "Current Product HPA Replicas",
    f'kube_horizontalpodautoscaler_status_current_replicas{{{NS}}}',
    12, 0, 6, 4,
    kind="stat", decimals=0
)

panel(
    4, "Maximum Product HPA Replicas",
    f'kube_horizontalpodautoscaler_spec_max_replicas{{{NS}}}',
    18, 0, 6, 4,
    kind="stat", decimals=0
)


# ===== RESOURCE MONITORING =====

panel(
    5, "Container CPU Usage",
    f'''1000 * sum by (container) (
      rate(container_cpu_usage_seconds_total{{
        {NS},
        container=~"frontend|product|order|postgres"
      }}[2m])
    )''',
    0, 4, 12, 8,
    unit="suffix:mCPU",
    legend="{{container}}"
)

panel(
    6, "Container Memory Usage",
    f'''sum by (container) (
      container_memory_working_set_bytes{{
        {NS},
        container=~"frontend|product|order|postgres"
      }}
    ) / 1024 / 1024''',
    12, 4, 12, 8,
    unit="suffix:MiB",
    legend="{{container}}"
)


# ===== APPLICATION PERFORMANCE =====

panel(
    7, "HTTP Request Throughput",
    f'''sum by (service) (
      rate(flask_http_request_total{{{NS}}}[2m])
    )''',
    0, 12, 12, 8,
    unit="reqps"
)

panel(
    8, "Average HTTP Response Time",
    f'''1000 *
    sum by (service) (
      rate(flask_http_request_duration_seconds_sum{{{NS}}}[2m])
    )
    /
    sum by (service) (
      rate(flask_http_request_duration_seconds_count{{{NS}}}[2m])
    )''',
    12, 12, 12, 8,
    unit="ms"
)

panel(
    9, "P95 HTTP Response Latency",
    f'''1000 * histogram_quantile(
      0.95,
      sum by (service, le) (
        rate(flask_http_request_duration_seconds_bucket{{{NS}}}[2m])
      )
    )''',
    0, 20, 12, 8,
    unit="ms"
)

panel(
    10, "HTTP Server Error Rate (5xx)",
    f'''100 *
    (
      sum by (service) (
        rate(flask_http_request_total{{
          {NS}, status=~"5.."
        }}[2m])
      )
      or
      0 * sum by (service) (
        rate(flask_http_request_total{{{NS}}}[2m])
      )
    )
    /
    sum by (service) (
      rate(flask_http_request_total{{{NS}}}[2m])
    )''',
    12, 20, 12, 8,
    unit="percent"
)


# ===== KUBERNETES SCALING =====

panel(
    11, "Deployment Replicas",
    f'kube_deployment_status_replicas_available{{{NS}}}',
    0, 28, 12, 8,
    legend="{{deployment}}",
    decimals=0
)

panel(
    12, "Product HPA Scaling",
    [
        f'kube_horizontalpodautoscaler_status_current_replicas{{{NS}}}',
        f'kube_horizontalpodautoscaler_status_desired_replicas{{{NS}}}',
        f'kube_horizontalpodautoscaler_spec_max_replicas{{{NS}}}'
    ],
    12, 28, 12, 8,
    legend=["Current", "Desired", "Maximum"],
    decimals=0
)

panel(
    13, "Container Restarts",
    f'''sum by (pod) (
      kube_pod_container_status_restarts_total{{{NS}}}
    )''',
    0, 36, 12, 8,
    legend="{{pod}}",
    decimals=0
)

panel(
    14, "Application Target Availability",
    f'up{{{NS}}}',
    12, 36, 12, 8,
    legend="{{pod}}",
    decimals=0
)


dashboard = {
    "id": None,
    "uid": "cloudmart-observability",
    "title": "CloudMart | Microservices Observability",
    "description": (
        "CloudMart monitoring on AWS EC2 using "
        "Kubernetes, Prometheus and Grafana."
    ),
    "tags": [
        "cloudmart",
        "devops",
        "kubernetes",
        "aws",
        "microservices"
    ],
    "timezone": "browser",
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "refresh": "15s",
    "time": {
        "from": "now-15m",
        "to": "now"
    },
    "templating": {
        "list": []
    },
    "annotations": {
        "list": []
    },
    "panels": panels
}

output = Path(__file__).with_name(
    "cloudmart-dashboard.json"
)

output.write_text(
    json.dumps(dashboard, indent=2) + "\n"
)

print(f"Dashboard created: {output}")
print(f"Total panels: {len(panels)}")
