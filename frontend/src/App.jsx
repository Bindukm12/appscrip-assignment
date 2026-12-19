import { useCallback, useEffect, useRef, useState } from "react";
import {
  WS_URL, getDevices, getEvents, getIncidents, getNotifications,
  getStats, getEvaluations, updateIncident,
} from "./api";
import Statistics from "./components/Statistics";
import DeviceList from "./components/DeviceList";
import EventList from "./components/EventList";
import IncidentList from "./components/IncidentList";
import NotificationList from "./components/NotificationList";
import EvaluationList from "./components/EvaluationList";
import "./style.css";

const upsert = (list, item, limit = 100) => {
  const i = list.findIndex((x) => x.id === item.id);
  if (i === -1) return [item, ...list].slice(0, limit);
  const copy = [...list];
  copy[i] = item;
  return copy;
};

export default function App() {
  const [devices, setDevices] = useState([]);
  const [events, setEvents] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [evaluations, setEvaluations] = useState([]);
  const [stats, setStats] = useState({});
  const [live, setLive] = useState(false);
  const [error, setError] = useState("");
  const timer = useRef(null);

  const refreshSmall = useCallback(() => {
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      getStats().then(setStats).catch(() => {});
      getEvaluations().then(setEvaluations).catch(() => {});
    }, 800);
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [d, e, i, n, s, ev] = await Promise.all([
        getDevices(), getEvents(), getIncidents(), getNotifications(), getStats(), getEvaluations(),
      ]);
      setDevices(d); setEvents(e); setIncidents(i);
      setNotifications(n); setStats(s); setEvaluations(ev);
      setError("");
    } catch {
      setError("Cannot reach the backend. Retrying...");
    }
  }, []);

  useEffect(() => {
    let ws, retry, closed = false;
    const handle = (msg) => {
      if (msg.kind === "event") setEvents((l) => upsert(l, msg.data, 50));
      if (msg.kind === "device") setDevices((l) => upsert(l, msg.data, 1000));
      if (msg.kind === "incident") setIncidents((l) => upsert(l, msg.data));
      if (msg.kind === "notification") setNotifications((l) => upsert(l, msg.data, 50));
      refreshSmall();
    };
    const connect = () => {
      ws = new WebSocket(WS_URL);
      ws.onopen = () => { setLive(true); loadAll(); };
      ws.onmessage = (e) => handle(JSON.parse(e.data));
      ws.onclose = () => {
        setLive(false);
        if (!closed) retry = setTimeout(connect, 2000);
      };
      ws.onerror = () => ws.close();
    };
    connect();
    return () => { closed = true; clearTimeout(retry); if (ws) ws.close(); };
  }, [loadAll, refreshSmall]);

  const onIncidentAction = async (id, status) => {
    try {
      const inc = await updateIncident(id, status);
      setIncidents((l) => upsert(l, inc));
      refreshSmall();
    } catch {
      setError("Could not update the incident");
    }
  };

  return (
    <div className="app">
      <header>
        <h1>Operations Dashboard</h1>
        <span className={`live ${live ? "on" : "off"}`}>{live ? "● Live" : "● Reconnecting..."}</span>
      </header>
      {error && <div className="error">{error}</div>}
      <Statistics stats={stats} />
      <DeviceList devices={devices} />
      <EventList events={events} />
      <IncidentList incidents={incidents} onAction={onIncidentAction} />
      <NotificationList notifications={notifications} />
      <EvaluationList evaluations={evaluations} />
    </div>
  );
}