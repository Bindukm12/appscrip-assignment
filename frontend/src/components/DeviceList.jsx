export default function DeviceList({ devices }) {
  return (
    <section>
      <h2>Devices</h2>
      <table>
        <thead><tr><th>Device ID</th><th>Name</th><th>Location</th><th>Status</th><th>Last seen</th></tr></thead>
        <tbody>
          {devices.map((d) => (
            <tr key={d.id}>
              <td>{d.device_id}</td><td>{d.name}</td><td>{d.location}</td>
              <td><span className={`badge ${d.status}`}>{d.status}</span></td>
              <td>{d.last_seen ? new Date(d.last_seen).toLocaleString() : "never"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}