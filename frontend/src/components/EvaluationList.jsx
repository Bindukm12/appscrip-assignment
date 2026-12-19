export default function EvaluationList({ evaluations }) {
  return (
    <section>
      <h2>Rule Evaluations</h2>
      <table>
        <thead><tr><th>Event</th><th>Rule</th><th>Matched</th><th>Reason</th><th>When</th></tr></thead>
        <tbody>
          {evaluations.slice(0, 20).map((v) => (
            <tr key={v.id}>
              <td>{v.event_ref.slice(0, 12)}</td><td>{v.rule_name}</td>
              <td>{v.matched ? "yes" : "no"}</td><td>{v.reason}</td>
              <td>{new Date(v.evaluated_at).toLocaleTimeString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}