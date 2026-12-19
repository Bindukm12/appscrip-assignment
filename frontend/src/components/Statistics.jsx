export default function Statistics({ stats }) {
  const cards = [
    ["Registered devices", stats.total_devices],
    ["Online devices", stats.online_devices],
    ["Incoming events", stats.total_events],
    ["Open incidents", stats.open_incidents],
  ];
  return (
    <div className="cards">
      {cards.map(([label, value]) => (
        <div className="card" key={label}>
          <div className="num">{value ?? "-"}</div>
          <div>{label}</div>
        </div>
      ))}
    </div>
  );
}