import { Fragment, useState } from "react";

export default function IncidentList({ incidents, onAction }) {
  const [openId, setOpenId] = useState(null);
  return (
    <section>
      <h2>Incidents</h2>
      <table>
        <thead>
          <tr><th>Incident</th><th>Device</th><th>Rule</th><th>Status</th><th>Count</th><th>Actions</th></tr>
        </thead>
        <tbody>
          {incidents.map((i) => (
            <Fragment key={i.id}>
              <tr>
                <td>{i.title}</td><td>{i.device_id}</td><td>{i.rule_name}</td>
                <td><span className={`badge ${i.status}`}>{i.status}</span></td>
                <td>{i.occurrence_count}</td>
                <td>
                  <button onClick={() => setOpenId(openId === i.id ? null : i.id)}>Details</button>{" "}
                  {i.status === "open" && (
                    <button onClick={() => onAction(i.id, "acknowledged")}>Acknowledge</button>
                  )}{" "}
                  {i.status !== "resolved" && (
                    <button onClick={() => onAction(i.id, "resolved")}>Resolve</button>
                  )}
                </td>
              </tr>
              {openId === i.id && (
                <tr>
                  <td colSpan="6" className="details">
                    {i.event_detail ? (
                      <>
                        Latest event: <b>{i.event_detail.event_id}</b> ({i.event_detail.event_type}) at{" "}
                        {new Date(i.event_detail.timestamp).toLocaleString()}
                        <br /><code>{JSON.stringify(i.event_detail.payload)}</code>
                      </>
                    ) : "No event attached (raised by a silence rule)"}
                    <br />Created: {new Date(i.created_at).toLocaleString()}
                    {i.resolved_at && <> | Resolved: {new Date(i.resolved_at).toLocaleString()}</>}
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </table>
    </section>
  );
}