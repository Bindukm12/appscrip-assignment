export default function EventList({ events }) {
  return (
    <section>
      <h2>Recent Events</h2>
      <table>
        <thead><tr><th>Event ID</th><th>Device</th><th>Type</th><th>Timestamp</th><th>Payload</th></tr></thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.id}>
              <td>{e.event_id.slice(0, 12)}</td><td>{e.device_id}</td><td>{e.event_type}</td>
              <td>{new Date(e.timestamp).toLocaleString()}</td>
              <td><code>{JSON.stringify(e.payload)}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}