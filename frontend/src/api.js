import axios from "axios";

export const WS_URL = "ws://localhost:8000/ws/operations/";
const http = axios.create({ baseURL: "http://localhost:8000/api" });

export const getDevices = () => http.get("/devices/").then((r) => r.data);
export const getEvents = () => http.get("/events/").then((r) => r.data);
export const getIncidents = () => http.get("/incidents/").then((r) => r.data);
export const getNotifications = () => http.get("/notifications/").then((r) => r.data);
export const getStats = () => http.get("/stats/").then((r) => r.data);
export const getEvaluations = () => http.get("/evaluations/").then((r) => r.data);
export const updateIncident = (id, status) =>
  http.patch(`/incidents/${id}/`, { status }).then((r) => r.data);