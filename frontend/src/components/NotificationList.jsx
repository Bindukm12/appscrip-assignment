export default function NotificationList({ notifications }) {
  return (
    <section>
      <h2>Notifications</h2>
      <table>
        <thead><tr><th>Message</th><th>Status</th><th>Attempts</th><th>Created at</th></tr></thead>
        <tbody>
          {notifications.map((n) => (
            <tr key={n.id}>
              <td>{n.message}</td>
              <td><span className={`badge ${n.status}`}>{n.status}</span></td>
              <td>{n.attempts}</td>
              <td>{new Date(n.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}