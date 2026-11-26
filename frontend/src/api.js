import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to inject JWT token into all outgoing requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

// Response interceptor to handle unauthorized 401s
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Clear token if expired or invalid
      if (!window.location.pathname.includes('/login')) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    return res.data;
  },
  register: async (userData) => {
    const res = await api.post('/auth/register', userData);
    return res.data;
  },
  getMe: async () => {
    const res = await api.get('/auth/me');
    return res.data;
  }
};

export const patientsAPI = {
  getAll: async () => {
    const res = await api.get('/patients');
    return res.data;
  },
  getById: async (id) => {
    const res = await api.get(`/patients/${id}`);
    return res.data;
  }
};

export const measurementsAPI = {
  getByPatient: async (patientId, limit = 180) => {
    const res = await api.get(`/measurements/${patientId}?limit=${limit}`);
    return res.data;
  },
  add: async (measurementData) => {
    const res = await api.post('/measurements', measurementData);
    return res.data;
  },
  uploadCsv: async (patientId, formData) => {
    const res = await api.post(`/measurements/upload-csv/${patientId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  }
};

export const predictionsAPI = {
  predictAll: async (patientId) => {
    const res = await api.post(`/predict/all/${patientId}`);
    return res.data;
  },
  predictDisease: async (disease, patientId, customFeatures = null) => {
    const res = await api.post(`/predict/${disease}`, {
      patient_id: patientId,
      custom_features: customFeatures
    });
    return res.data;
  },
  getTrends: async (patientId) => {
    const res = await api.get(`/trends/${patientId}`);
    return res.data;
  },
  getExplanations: async (predictionId) => {
    const res = await api.get(`/explanations/${predictionId}`);
    return res.data;
  },
  getPatientPredictions: async (patientId) => {
    const res = await api.get(`/predictions/${patientId}`);
    return res.data;
  }
};

export const alertsAPI = {
  getAll: async (patientId = null, status = null) => {
    let url = '/alerts';
    const params = [];
    if (patientId) params.push(`patient_id=${patientId}`);
    if (status) params.push(`status_filter=${status}`);
    if (params.length) url += `?${params.join('&')}`;
    const res = await api.get(url);
    return res.data;
  },
  acknowledge: async (alertId) => {
    const res = await api.post(`/alerts/${alertId}/acknowledge`);
    return res.data;
  }
};

export const simulatorAPI = {
  nextDay: async (patientId) => {
    const res = await api.post(`/simulate/${patientId}/next-day`);
    return res.data;
  }
};

export default api;
