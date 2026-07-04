import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";

export default function NavBar() {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const ticker = query.trim().toUpperCase();
    if (ticker) {
      navigate(`/stock/${encodeURIComponent(ticker)}`);
      setQuery("");
    }
  }

  return (
    <header className="ledger-header">
      <div className="ledger-header__brand">
        <span className="ledger-header__mark">§</span>
        <div>
          <div className="ledger-header__title">Value Investor</div>
          <div className="ledger-header__subtitle">Graham &amp; Buffett working ledger</div>
        </div>
      </div>
      <nav className="ledger-header__nav">
        <NavLink to="/" end className={({ isActive }) => (isActive ? "is-active" : "")}>
          Holdings
        </NavLink>
      </nav>
      <form className="ledger-header__search" onSubmit={onSubmit}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Look up ticker…"
          aria-label="Look up ticker"
        />
      </form>
    </header>
  );
}
