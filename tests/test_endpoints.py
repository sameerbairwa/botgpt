def test_create_conversation(client):
    response = client.post("/api/v1/conversations", json={
        "user_email": "test@example.com",
        "mode": "open",
        "metadata_json": {}
    })
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "open" # Matches what we sent
    assert "id" in data
    assert "user_id" in data
    assert data["messages"] == []

def test_send_message_flow(client):
    # 1. Create conversation
    create_res = client.post("/api/v1/conversations", json={
        "user_email": "test@example.com",
        "mode": "open"
    })
    conv_id = create_res.json()["id"]
    
    # 2. Send message
    msg_res = client.post(f"/api/v1/conversations/{conv_id}/messages", json={
        "message": "Hello AI, limit response to 5 words."
    })
    assert msg_res.status_code == 200
    data = msg_res.json()
    
    # With real API key, check that response exists and is a string
    assert "response" in data
    assert isinstance(data["response"], str)
    assert len(data["response"]) > 0
    # We can't assert exact content anymore
    
    # 3. Check history
    get_res = client.get(f"/api/v1/conversations/{conv_id}")
    history = get_res.json()
    assert len(history["messages"]) == 2 # User + Assistant

def test_rag_mode_ingestion(client):
    # Test Ingestion (Real or minimal)
    # RAG ingestion might be heavy, but we test basic flow
    ingest_res = client.post("/api/v1/documents/ingest?content=TestDoc&source=manual_upload")
    assert ingest_res.status_code == 200
    assert ingest_res.json()["chunks_added"] > 0
    
    # Test RAG Conversation
    create_res = client.post("/api/v1/conversations", json={
        "user_email": "rag@example.com",
        "mode": "rag"
    })
    conv_id = create_res.json()["id"]
    
    msg_res = client.post(f"/api/v1/conversations/{conv_id}/messages", json={
        "message": "Query based on doc"
    })
    assert msg_res.status_code == 200
    data = msg_res.json()
    assert "response" in data
    assert len(data["response"]) > 0
