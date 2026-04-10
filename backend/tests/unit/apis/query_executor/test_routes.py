
import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi import Request, HTTPException
from app.apis.query_executor.routes import execute_query
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.schemas import APIResponse

@pytest.fixture
def mock_request():
    req = Mock(spec=Request)
    req.state.request_id = "test-req-id"
    return req

@pytest.fixture
def mock_conn_request():
    return DatabaseConnectionRequest(
        database_type=DatabaseType.POSTGRESQL,
        host="localhost",
        port=5432,
        username="user",
        password="password",
        database="db"
    )

@pytest.fixture
def mock_db():
    return Mock()

@pytest.mark.asyncio
class TestQueryExecutorRoutes:
    async def test_execute_query_success(self, mock_request, mock_conn_request, mock_db):
        sql_query = "SELECT * FROM users"
        rows = [{"id": 1, "name": "Test"}]
        columns = ["id", "name"]
        total_count = 1
        
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec, \
             patch("app.apis.query_executor.routes.qe_utils.format_query_results") as mock_format:
            
            mock_exec.return_value = (rows, columns, total_count)
            mock_format.return_value = rows
            
            response = await execute_query(
                request=mock_request,
                conn_request=mock_conn_request,
                sql_query=sql_query,
                limit=10,
                bypass_safety_checks=False,
                db=mock_db
            )
            
            assert isinstance(response, APIResponse)
            assert response.success is True
            assert response.data["total_count"] == 1
            assert response.data["page"] == 1
            assert response.data["total_pages"] == 1

    async def test_execute_query_pagination(self, mock_request, mock_conn_request, mock_db):
        sql_query = "SELECT * FROM users OFFSET 20 LIMIT 10"
        rows = []
        columns = ["id"]
        total_count = 25
        
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec, \
             patch("app.apis.query_executor.routes.qe_utils.format_query_results") as mock_format:
            
            mock_exec.return_value = (rows, columns, total_count)
            mock_format.return_value = rows
            
            response = await execute_query(
                request=mock_request,
                conn_request=mock_conn_request,
                sql_query=sql_query,
                limit=10,
                bypass_safety_checks=False,
                db=mock_db
            )
            
            assert response.data["page"] == 3  # (20 // 10) + 1
            assert response.data["total_pages"] == 3 # (25 + 9) // 10
            assert response.data["has_next"] is False
            assert response.data["has_previous"] is True

    async def test_execute_query_error(self, mock_request, mock_conn_request, mock_db):
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec:
            mock_exec.side_effect = Exception("DB Error")
            
            with pytest.raises(HTTPException) as exc:
                await execute_query(
                    request=mock_request,
                    conn_request=mock_conn_request,
                    sql_query="SELECT 1",
                    db=mock_db
                )
            assert exc.value.status_code == 400

    async def test_execute_query_elasticsearch_delete_preview(self, mock_request, mock_db):
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pwd",
            database="index"
        )
        sql_query = "DELETE FROM index WHERE id=1"
        rows = [{"id": 1}]
        columns = ["id"]
        total_count = 1
        
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec, \
             patch("app.apis.query_executor.routes.qe_utils.detect_elasticsearch_delete_preview") as mock_detect, \
             patch("app.apis.query_executor.routes.qe_utils.format_query_results") as mock_format:
            
            mock_detect.return_value = (True, ["Delete Preview"])
            mock_exec.return_value = (rows, columns, total_count)
            mock_format.return_value = rows
            
            response = await execute_query(
                request=mock_request,
                conn_request=conn_request,
                sql_query=sql_query,
                limit=10,
                bypass_safety_checks=False,
                db=mock_db
            )
            
            assert "preview" in response.message.lower()
            assert response.data["warnings"] == ["Delete Preview"]

    async def test_execute_query_neo4j_graph_data(self, mock_request, mock_conn_request, mock_db):
        sql_query = "MATCH (n) RETURN n"
        
        # Mock rows object with _graph_data attribute
        class GraphRows(list):
             def __init__(self, data):
                 super().__init__(data)
                 self._graph_data = {"nodes": [1]}

        rows = GraphRows([{"n": 1}])
        columns = ["n"]
        total_count = 1
        
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec, \
             patch("app.apis.query_executor.routes.qe_utils.format_query_results") as mock_format:
            
            mock_exec.return_value = (rows, columns, total_count)
            mock_format.return_value = rows
            
            response = await execute_query(
                request=mock_request,
                conn_request=mock_conn_request,
                sql_query=sql_query,
                limit=10,
                bypass_safety_checks=False,
                db=mock_db
            )
            
            assert "graph_data" in response.data
            assert response.data["graph_data"] == {"nodes": [1]}

    async def test_execute_query_warning_response(self, mock_request, mock_conn_request, mock_db):
        rows = [{"status": "warning", "message": "Custom Warning"}]
        columns = ["status"]
        
        with patch("app.apis.query_executor.routes.query_executor.execute_query", new_callable=AsyncMock) as mock_exec, \
             patch("app.apis.query_executor.routes.qe_utils.format_query_results") as mock_format:
            
            mock_exec.return_value = (rows, columns, 1)
            mock_format.return_value = rows
            
            response = await execute_query(
                request=mock_request,
                conn_request=mock_conn_request,
                sql_query="MATCH...",
                limit=10,
                bypass_safety_checks=False,
                db=mock_db
            )
            
            assert "Custom Warning" in response.message
