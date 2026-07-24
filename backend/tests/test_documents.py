import io

def get_auth_headers(client, email="user@example.com", password="password123"):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "role": "admin"}
    )
    res = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password}
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_upload_document(client):
    headers = get_auth_headers(client)
    
    # Create simple text file in memory
    file_content = b"This is employee leave policy document text details. Standard annual leave rules apply here."
    file = io.BytesIO(file_content)
    
    response = client.post(
        "/api/v1/documents/upload",
        files={"files": ("leave_policy.txt", file, "text/plain")},
        headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "leave_policy.txt"
    assert data[0]["category"] in ["HR", "Research", "Unknown", "Operations", "Finance", "Legal", "Sales", "Marketing", "Engineering", "Procurement"] # HR/Operations due to classification or fallback
    assert data[0]["version"] == 1

def test_duplicate_upload(client):
    headers = get_auth_headers(client, "dup@example.com", "password123")
    
    # Upload first time
    file_content = b"Some unique file details."
    file1 = io.BytesIO(file_content)
    client.post(
        "/api/v1/documents/upload",
        files={"files": ("file.txt", file1, "text/plain")},
        headers=headers
    )
    
    # Upload identical content
    file2 = io.BytesIO(file_content)
    response = client.post(
        "/api/v1/documents/upload",
        files={"files": ("file.txt", file2, "text/plain")},
        headers=headers
    )
    assert response.status_code == 409 # Conflict exact duplicate

def test_list_and_delete_document(client):
    headers = get_auth_headers(client, "list@example.com", "password123")
    file = io.BytesIO(b"List test document text.")
    
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"files": ("list_test.txt", file, "text/plain")},
        headers=headers
    )
    doc_id = upload_res.json()[0]["id"]
    
    # List active documents
    list_res = client.get("/api/v1/documents", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1
    
    # Soft delete
    del_res = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert del_res.status_code == 200
    
    # Verify not in active list
    list_res2 = client.get("/api/v1/documents", headers=headers)
    assert not any(d["id"] == doc_id for d in list_res2.json())
