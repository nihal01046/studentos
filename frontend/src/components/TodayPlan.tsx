const tasks = [
  { min: 25, title: "Build a responsive card layout", why: "Layout is everyday frontend work." },
  { min: 20, title: "Practise JavaScript array methods", why: "Useful before a coding round." },
  { min: 15, title: "Write two resume lines about a project", why: "Ready for the next campus drive." },
];

const css = `
.tp{max-width:28rem;width:100%;box-sizing:border-box;padding:1.5rem;border-radius:16px;background:#1e293b;color:#f1f5f9;font-family:inherit}
.tp h2{margin:0 0 .25rem;font-size:1.5rem;line-height:1.25}
.tp p{margin:0;color:#b6c2d4;font-size:.9rem}
.tp-bar{display:flex;gap:3px;height:10px;margin:1.25rem 0}
.tp-bar span{background:#334155;border-radius:3px;overflow:hidden}
.tp-bar i{display:block;height:100%;background:#0067ff;transform-origin:left;animation:tp-fill .9s ease-in-out both}
.tp ol{list-style:none;margin:0;padding:0}
.tp li{display:flex;gap:1rem;padding:.75rem 0;animation:tp-on .9s ease both}
.tp li b{flex:0 0 3.5rem;color:#93c5fd}
.tp li strong{display:block}
@keyframes tp-fill{from{transform:scaleX(0)}}
@keyframes tp-on{from{opacity:.25}}
@media (prefers-reduced-motion:reduce){.tp *{animation:none!important}}
`;

export default function TodayPlan() {
  return (
    <section className="tp" aria-label="Example plan for today">
      <style>{css}</style>
      <h2>You have 60 minutes. Do these three things.</h2>
      <p>Example for a Frontend Developer</p>
      <div className="tp-bar" aria-hidden="true">
        {tasks.map((t, i) => (
          <span key={t.title} style={{ flex: t.min }}>
            <i style={{ animationDelay: `${0.4 + i}s` }} />
          </span>
        ))}
      </div>
      <ol>
        {tasks.map((t, i) => (
          <li key={t.title} style={{ animationDelay: `${0.4 + i}s` }}>
            <b>{t.min} min</b>
            <div>
              <strong>{t.title}</strong>
              <p>{t.why}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
