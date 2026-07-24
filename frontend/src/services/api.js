const API_BASE_URL = 'http://localhost:8000/api/v1';

const getHeaders = (token) => {
  const headers = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
};

export const api = {
  // Auth
  async login(email, password) {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const res = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: formData,
    });

    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || 'Login failed.');
    }
    return res.json();
  },

  async register(email, password, role = 'employee') {
    const res = await fetch(`${API_BASE_URL}/auth/register`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email, password, role }),
    });

    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || 'Registration failed.');
    }
    return res.json();
  },

  async getProfile(token) {
    const res = await fetch(`${API_BASE_URL}/auth/me`, {
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to fetch profile.');
    return res.json();
  },

  // Documents
  async getDocuments(token, category = '') {
    const url = category ? `${API_BASE_URL}/documents?category=${category}` : `${API_BASE_URL}/documents`;
    const res = await fetch(url, { headers: getHeaders(token) });
    if (!res.ok) throw new Error('Failed to fetch documents.');
    return res.json();
  },

  async getDeletedDocuments(token) {
    const res = await fetch(`${API_BASE_URL}/documents/deleted`, { headers: getHeaders(token) });
    if (!res.ok) throw new Error('Failed to fetch deleted documents.');
    return res.json();
  },

  async getDocumentDetails(token, docId) {
    const res = await fetch(`${API_BASE_URL}/documents/${docId}`, { headers: getHeaders(token) });
    if (!res.ok) throw new Error('Failed to fetch document details.');
    return res.json();
  },

  async uploadDocuments(token, files) {
    const formData = new FormData();
    for (const file of files) {
      formData.append('files', file);
    }

    const res = await fetch(`${API_BASE_URL}/documents/upload`, {
      method: 'POST',
      headers: getHeaders(token),
      body: formData,
    });

    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || 'Document upload failed.');
    }
    return res.json();
  },

  async updateCategory(token, docId, category, status = 'approved') {
    const res = await fetch(`${API_BASE_URL}/documents/${docId}/category`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...getHeaders(token),
      },
      body: JSON.stringify({ category, category_status: status }),
    });
    if (!res.ok) throw new Error('Failed to update category.');
    return res.json();
  },

  async restoreDocument(token, docId) {
    const res = await fetch(`${API_BASE_URL}/documents/${docId}/restore`, {
      method: 'POST',
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to restore document.');
    return res.json();
  },

  async deleteDocument(token, docId, permanent = false) {
    const res = await fetch(`${API_BASE_URL}/documents/${docId}?permanent=${permanent}`, {
      method: 'DELETE',
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to delete document.');
    return res.json();
  },

  async summarizeDocument(token, docId, summaryType = 'general', focusQuery = '') {
    let url = `${API_BASE_URL}/documents/${docId}/summarize?summary_type=${summaryType}`;
    if (focusQuery) {
      url += `&focus_query=${encodeURIComponent(focusQuery)}`;
    }
    const res = await fetch(url, {
      method: 'POST',
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to generate summary.');
    return res.json();
  },

  async compareVersions(token, docId, v1, v2) {
    const res = await fetch(`${API_BASE_URL}/documents/${docId}/compare/${v1}/${v2}`, {
      headers: getHeaders(token),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to compare document versions.');
    }
    return res.json();
  },

  // Semantic Search
  async semanticSearch(token, query, limit = 5, category = '') {
    const res = await fetch(`${API_BASE_URL}/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getHeaders(token),
      },
      body: JSON.stringify({ query, limit, category: category || null }),
    });
    if (!res.ok) throw new Error('Search request failed.');
    return res.json();
  },

  // RAG QA
  async askQuestion(token, query, history = [], provider = '', modelName = '') {
    const res = await fetch(`${API_BASE_URL}/qa`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getHeaders(token),
      },
      body: JSON.stringify({
        query,
        history,
        provider: provider || null,
        model_name: modelName || null,
      }),
    });
    if (!res.ok) throw new Error('QA Request failed.');
    return res.json();
  },

  // Dashboard Stats
  async getDashboardStats(token) {
    const res = await fetch(`${API_BASE_URL}/dashboard/stats`, {
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to load dashboard statistics.');
    return res.json();
  },

  // Departments Management
  async getDepartments(token) {
    const res = await fetch(`${API_BASE_URL}/documents/departments`, {
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to fetch departments.');
    return res.json();
  },

  async createDepartment(token, name) {
    const res = await fetch(`${API_BASE_URL}/documents/departments`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getHeaders(token),
      },
      body: JSON.stringify({ name }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to create department.');
    }
    return res.json();
  },

  async deleteDepartment(token, name) {
    const res = await fetch(`${API_BASE_URL}/documents/departments/${encodeURIComponent(name)}`, {
      method: 'DELETE',
      headers: getHeaders(token),
    });
    if (!res.ok) throw new Error('Failed to delete department.');
    return res.json();
  },
};
