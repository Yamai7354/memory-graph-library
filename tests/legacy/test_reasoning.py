import pytest

class TestReasoningEdges:

    @pytest.mark.integration
    def test_no_self_loops_in_graph(self, neo4j_driver):
        """MG-301: Ensure no reasoning edge creates a self-loop on a single Memory node."""
        query = "MATCH (m:Memory)-[r]->(m) RETURN count(r) AS bad_edges"
        with neo4j_driver.session() as session:
            result = session.run(query)
            record = result.single()
            assert record["bad_edges"] == 0, f"Found {record['bad_edges']} self-loops in the graph!"
