import os
import requests
import json
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SUPERSET_URL = 'http://localhost:8088'
USERNAME = 'admin'
PASSWORD = 'admin'
DATABASE_ID = 1

class SupersetDashboardCreator:
    def __init__(self):
        self.session = requests.Session()
        self.access_token = None
        self.csrf_token = None
        self._login()
        self._get_csrf_token()
    
    def _login(self):
        url = f"{SUPERSET_URL}/api/v1/security/login"
        response = self.session.post(url, json={
            'username': USERNAME,
            'password': PASSWORD,
            'provider': 'db',
            'refresh': True
        })
        response.raise_for_status()
        self.access_token = response.json()['access_token']
        self.session.headers.update({
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        })
        print('SUCCESS: Login successful')
    
    def _get_csrf_token(self):
        url = f"{SUPERSET_URL}/api/v1/security/csrf_token/"
        response = self.session.get(url)
        if response.status_code == 200:
            self.csrf_token = response.json()['result']
            self.session.headers.update({
                'X-CSRFToken': self.csrf_token
            })
            print('SUCCESS: CSRF token obtained')
    
    def get_or_create_dataset(self):
        url = f"{SUPERSET_URL}/api/v1/dataset/"
        
        # Проверяем существующие датасеты
        params = {"q": json.dumps({"filters": [{"col": "table_name", "opr": "eq", "value": "dashboard_data_mv"}]})}
        response = self.session.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get('result'):
                dataset_id = data['result'][0].get('id')
                if dataset_id:
                    print(f'Using existing dataset (ID: {dataset_id})')
                    return dataset_id
        
        # Создаём новый датасет
        dataset = {
            "database": DATABASE_ID,
            "schema": "kaiten",
            "table_name": "dashboard_data_mv"
        }
        response = self.session.post(url, json=dataset)
        if response.status_code in [200, 201]:
            result = response.json().get('result', {})
            dataset_id = result.get('id')
            if dataset_id:
                print(f'Created new dataset (ID: {dataset_id})')
                return dataset_id
        
        print(f'ERROR creating dataset: {response.status_code}')
        print(f'Response: {response.text[:500]}')
        return None
    
    def create_chart(self, name, chart_type, params, dataset_id):
        url = f"{SUPERSET_URL}/api/v1/chart/"
        chart = {
            "slice_name": name,
            "viz_type": chart_type,
            "params": json.dumps(params),
            "datasource_id": dataset_id,
            "datasource_type": "table"
        }
        response = self.session.post(url, json=chart)
        if response.status_code in [200, 201]:
            result = response.json().get('result', {})
            chart_id = result.get('id')
            if chart_id:
                print(f'Created chart: {name} (ID: {chart_id})')
                return chart_id
        print(f'ERROR creating chart {name}: {response.status_code}')
        print(f'Response: {response.text[:300]}')
        return None
    
    def create_dashboard(self, title, chart_ids):
        url = f"{SUPERSET_URL}/api/v1/dashboard/"
        positions = {}
        for i, chart_id in enumerate(chart_ids):
            row = i // 2
            col = (i % 2) * 6
            positions[f"CHART-{i+1}"] = {
                "id": f"CHART-{i+1}",
                "type": "CHART",
                "children": [],
                "meta": {"width": 6, "height": 50},
                "slice_id": chart_id,
                "col": col,
                "row": row
            }
        dashboard = {
            "dashboard_title": title,
            "position_json": json.dumps(positions),
            "json_metadata": json.dumps({
                "filter_scopes": {
                    "board_name": {"scope": ["ROOT_ID"], "immune": []},
                    "task_type": {"scope": ["ROOT_ID"], "immune": []},
                    "week": {"scope": ["ROOT_ID"], "immune": []}
                },
                "refresh_frequency": 3600
            })
        }
        response = self.session.post(url, json=dashboard)
        if response.status_code in [200, 201]:
            result = response.json().get('result', {})
            dashboard_id = result.get('id')
            if dashboard_id:
                print(f'Created dashboard: {title} (ID: {dashboard_id})')
                print(f'URL: {SUPERSET_URL}/superset/dashboard/{dashboard_id}/')
                return dashboard_id
        print(f'ERROR creating dashboard: {response.status_code}')
        print(f'Response: {response.text[:300]}')
        return None
    
    def build(self):
        print('Building dashboard...')
        dataset_id = self.get_or_create_dataset()
        if not dataset_id:
            return
        
        charts = []
        
        chart1 = self.create_chart(
            "Distribution by task type",
            "pie",
            {
                "metrics": [{"label": "count", "expressionType": "SQL", "sqlExpression": "COUNT(*)"}],
                "groupby": ["task_type"],
                "row_limit": 50,
                "color_scheme": "supersetColors"
            },
            dataset_id
        )
        if chart1:
            charts.append(chart1)
        
        chart2 = self.create_chart(
            "Cards by column",
            "bar",
            {
                "metrics": [{"label": "count", "expressionType": "SQL", "sqlExpression": "COUNT(*)"}],
                "groupby": ["column_name"],
                "row_limit": 20,
                "color_scheme": "blue_scale"
            },
            dataset_id
        )
        if chart2:
            charts.append(chart2)
        
        chart3 = self.create_chart(
            "Closed tasks by type",
            "bar",
            {
                "metrics": [{"label": "count", "expressionType": "SQL", "sqlExpression": "COUNT(*)"}],
                "groupby": ["task_type"],
                "row_limit": 20,
                "filters": [{"col": "is_closed", "op": "==", "val": True}],
                "color_scheme": "green_scale"
            },
            dataset_id
        )
        if chart3:
            charts.append(chart3)
        
        chart4 = self.create_chart(
            "Weekly closing dynamics",
            "line",
            {
                "metrics": [{"label": "count", "expressionType": "SQL", "sqlExpression": "COUNT(*)"}],
                "groupby": ["task_type"],
                "row_limit": 100,
                "x_axis": "week",
                "color_scheme": "supersetColors",
                "filters": [{"col": "is_closed", "op": "==", "val": True}]
            },
            dataset_id
        )
        if chart4:
            charts.append(chart4)
        
        chart5 = self.create_chart(
            "Avg time in columns",
            "bar",
            {
                "metrics": [{"label": "avg_hours", "expressionType": "SQL", "sqlExpression": "ROUND(AVG(hours_in_column), 2)"}],
                "groupby": ["column_name"],
                "row_limit": 20,
                "color_scheme": "orange_scale"
            },
            dataset_id
        )
        if chart5:
            charts.append(chart5)
        
        if charts:
            self.create_dashboard("Kaiten Analytics Dashboard", charts)
        else:
            print('No charts created')

if __name__ == "__main__":
    try:
        creator = SupersetDashboardCreator()
        creator.build()
    except Exception as e:
        print(f'ERROR: {e}')
