import { useEffect, useState } from "react";
import {
  addCompany,
  createJob,
  deleteJob,
  fetchJobs,
  fetchSummary,
  scanAllCompanies,
  seedCompanies,
  updateJob,
} from "./api";
import type { JobPosting, JobStatus, SummaryResponse } from "./types";

const TABS: { key: JobStatus; label: string }[] = [
  { key: "apply", label: "Apply" },
  { key: "in_progress", label: "In Progress" },
  { key: "done", label: "Done" },
];

type EditableField = "company_name" | "role" | "apply_url";

export function App() {
  const [activeTab, setActiveTab] = useState<JobStatus>("apply");
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [summary, setSummary] = useState<SummaryResponse>({
    counts: { apply: 0, in_progress: 0, done: 0 },
    companies: 0,
    racing_companies: 0,
  });
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [editingCell, setEditingCell] = useState<{
    id: number;
    field: EditableField;
    value: string;
  } | null>(null);

  const [racingOnly, setRacingOnly] = useState(false);
  const [earlyOnly, setEarlyOnly] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string>("Ready");

  const [showAddRow, setShowAddRow] = useState(false);
  const [newRow, setNewRow] = useState({
    company_name: "",
    role: "",
    apply_url: "",
    is_racing: true,
  });

  const [showAddCompany, setShowAddCompany] = useState(false);
  const [newCompany, setNewCompany] = useState({
    name: "",
    website_url: "",
    careers_url: "",
    is_racing: true,
  });

  async function loadData(tab = activeTab) {
    setLoading(true);
    try {
      const [jobList, sum] = await Promise.all([
        fetchJobs({ status: tab, racingOnly, earlyOnly, q: search }),
        fetchSummary(),
      ]);
      setJobs(jobList);
      setSummary(sum);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Failed to load jobs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData(activeTab);
  }, [activeTab, racingOnly, earlyOnly, search]);

  const selectedJob = jobs.find((j) => j.id === selectedId) ?? null;

  async function handleMoveStatus(job: JobPosting, target: JobStatus) {
    if (job.status === target) return;
    try {
      await updateJob(job.id, { status: target });
      setStatusMessage(`Moved "${job.company_name} — ${job.role}" to ${target.replace("_", " ")}`);
      setSelectedId(null);
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Update failed");
    }
  }

  async function handleSaveCell() {
    if (!editingCell) return;
    const { id, field, value } = editingCell;
    setEditingCell(null);
    const trimmed = value.trim();
    if (!trimmed) return;
    try {
      await updateJob(id, { [field]: trimmed });
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Cell edit failed");
    }
  }

  async function handleDeleteSelected() {
    if (!selectedJob) return;
    try {
      await deleteJob(selectedJob.id);
      setSelectedId(null);
      setStatusMessage(`Deleted "${selectedJob.company_name} — ${selectedJob.role}"`);
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function handleScan(racingOnlyScan: boolean) {
    setScanning(true);
    setStatusMessage(
      racingOnlyScan
        ? "Scouring racing company career pages..."
        : "Scouring all seeded career pages..."
    );
    try {
      await seedCompanies();
      const { results } = await scanAllCompanies({
        racing_only: racingOnlyScan,
        only_intern_or_new_grad: earlyOnly,
      });
      const createdTotal = results.reduce((acc, r) => acc + r.created, 0);
      const okCount = results.filter((r) => r.status === "ok").length;
      setStatusMessage(
        `Scan complete: ${createdTotal} new roles added (${okCount}/${results.length} sites matched).`
      );
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setScanning(false);
    }
  }

  async function handleCreateRow(e: React.FormEvent) {
    e.preventDefault();
    if (!newRow.company_name.trim() || !newRow.role.trim() || !newRow.apply_url.trim()) return;
    try {
      await createJob({
        ...newRow,
        status: activeTab,
      });
      setNewRow({ company_name: "", role: "", apply_url: "", is_racing: true });
      setShowAddRow(false);
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Could not add row");
    }
  }

  async function handleCreateCompany(e: React.FormEvent) {
    e.preventDefault();
    if (!newCompany.name.trim() || !newCompany.website_url.trim()) return;
    try {
      await addCompany(newCompany);
      setNewCompany({ name: "", website_url: "", careers_url: "", is_racing: true });
      setShowAddCompany(false);
      setStatusMessage(`Added company "${newCompany.name}". Click Scan Careers to scour it.`);
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Could not add company");
    }
  }

  return (
    <div className="hub-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-title">Job Application Hub</span>
          <span className="brand-sub">CS / Math &apos;27 • Racing Priority • Direct Apply</span>
        </div>

        <div className="toolbar">
          <input
            className="input"
            type="search"
            placeholder="Filter company or role..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button
            className={`btn ${racingOnly ? "btn-active" : ""}`}
            onClick={() => setRacingOnly((v) => !v)}
          >
            Racing Only
          </button>
          <button
            className={`btn ${earlyOnly ? "btn-active" : ""}`}
            onClick={() => setEarlyOnly((v) => !v)}
          >
            Intern / New Grad
          </button>
          <button
            className="btn"
            disabled={scanning}
            onClick={() => void handleScan(true)}
          >
            {scanning ? "Scanning..." : "Scan Racing"}
          </button>
          <button
            className="btn"
            disabled={scanning}
            onClick={() => void handleScan(false)}
          >
            {scanning ? "Scanning..." : "Scan All"}
          </button>
        </div>
      </header>

      <div className="action-bar">
        <div className="action-group">
          <button className="btn" onClick={() => setShowAddRow(true)}>
            + Add Row
          </button>
          <button className="btn" onClick={() => setShowAddCompany(true)}>
            + Add Company
          </button>
        </div>

        <div className="action-group">
          <span className="action-label">
            {selectedJob
              ? `Selected: ${selectedJob.company_name} — ${selectedJob.role}`
              : "Click a row to move status • Double-click cell to edit"}
          </span>
          {selectedJob && (
            <>
              {TABS.map((t) => (
                <button
                  key={t.key}
                  className={`btn ${selectedJob.status === t.key ? "btn-active" : ""}`}
                  onClick={() => void handleMoveStatus(selectedJob, t.key)}
                >
                  Move to {t.label}
                </button>
              ))}
              <button className="btn" onClick={() => void handleDeleteSelected()}>
                Delete
              </button>
            </>
          )}
        </div>
      </div>

      <main className="sheet-wrapper">
        <table className="excel-table">
          <thead>
            <tr>
              <th className="col-company">Company</th>
              <th className="col-role">Role</th>
              <th className="col-link">Apply Link</th>
            </tr>
          </thead>
          <tbody>
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={3} className="empty-cell">
                  {loading
                    ? "Loading..."
                    : 'No rows in this sheet yet. Click "Scan Racing", "Scan All", or "+ Add Row".'}
                </td>
              </tr>
            ) : (
              jobs.map((job) => {
                const isSelected = job.id === selectedId;
                return (
                  <tr
                    key={job.id}
                    className={isSelected ? "row-selected" : ""}
                    onClick={() => setSelectedId(isSelected ? null : job.id)}
                  >
                    <td
                      className="col-company"
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        setEditingCell({
                          id: job.id,
                          field: "company_name",
                          value: job.company_name,
                        });
                      }}
                    >
                      {editingCell?.id === job.id && editingCell.field === "company_name" ? (
                        <input
                          autoFocus
                          className="cell-input"
                          value={editingCell.value}
                          onChange={(e) =>
                            setEditingCell({ ...editingCell, value: e.target.value })
                          }
                          onBlur={() => void handleSaveCell()}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") void handleSaveCell();
                            if (e.key === "Escape") setEditingCell(null);
                          }}
                        />
                      ) : (
                        <>
                          {job.is_racing && <span className="racing-tag">RACE</span>}
                          {job.company_name}
                        </>
                      )}
                    </td>

                    <td
                      className="col-role"
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        setEditingCell({
                          id: job.id,
                          field: "role",
                          value: job.role,
                        });
                      }}
                    >
                      {editingCell?.id === job.id && editingCell.field === "role" ? (
                        <input
                          autoFocus
                          className="cell-input"
                          value={editingCell.value}
                          onChange={(e) =>
                            setEditingCell({ ...editingCell, value: e.target.value })
                          }
                          onBlur={() => void handleSaveCell()}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") void handleSaveCell();
                            if (e.key === "Escape") setEditingCell(null);
                          }}
                        />
                      ) : (
                        job.role
                      )}
                    </td>

                    <td
                      className="col-link"
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        setEditingCell({
                          id: job.id,
                          field: "apply_url",
                          value: job.apply_url,
                        });
                      }}
                    >
                      {editingCell?.id === job.id && editingCell.field === "apply_url" ? (
                        <input
                          autoFocus
                          className="cell-input"
                          value={editingCell.value}
                          onChange={(e) =>
                            setEditingCell({ ...editingCell, value: e.target.value })
                          }
                          onBlur={() => void handleSaveCell()}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") void handleSaveCell();
                            if (e.key === "Escape") setEditingCell(null);
                          }}
                        />
                      ) : (
                        <a
                          className="apply-link"
                          href={job.apply_url}
                          target="_blank"
                          rel="noreferrer"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {job.apply_url}
                        </a>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </main>

      <footer className="sheet-tabs">
        <div className="tabs-left">
          {TABS.map((tab) => (
            <button
              key={tab.key}
              className={`sheet-tab ${activeTab === tab.key ? "active" : ""}`}
              onClick={() => {
                setSelectedId(null);
                setActiveTab(tab.key);
              }}
            >
              {tab.label} ({summary.counts[tab.key]})
            </button>
          ))}
        </div>
        <div className="status-bar">
          <span>
            Companies: {summary.companies} ({summary.racing_companies} racing)
          </span>
          <span>{statusMessage}</span>
        </div>
      </footer>

      {showAddRow && (
        <div className="modal-backdrop" onClick={() => setShowAddRow(false)}>
          <form
            className="modal"
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => void handleCreateRow(e)}
          >
            <div className="modal-title">Add Job Row</div>
            <div className="form-field">
              <label>Company</label>
              <input
                className="input"
                required
                value={newRow.company_name}
                onChange={(e) => setNewRow({ ...newRow, company_name: e.target.value })}
                placeholder="e.g. Andretti Global"
              />
            </div>
            <div className="form-field">
              <label>Role</label>
              <input
                className="input"
                required
                value={newRow.role}
                onChange={(e) => setNewRow({ ...newRow, role: e.target.value })}
                placeholder="e.g. Telemetry Software Intern"
              />
            </div>
            <div className="form-field">
              <label>Apply Link</label>
              <input
                className="input"
                type="url"
                required
                value={newRow.apply_url}
                onChange={(e) => setNewRow({ ...newRow, apply_url: e.target.value })}
                placeholder="https://..."
              />
            </div>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={newRow.is_racing}
                onChange={(e) => setNewRow({ ...newRow, is_racing: e.target.checked })}
              />
              Racing / Motorsport Company
            </label>
            <div className="modal-actions">
              <button type="button" className="btn" onClick={() => setShowAddRow(false)}>
                Cancel
              </button>
              <button type="submit" className="btn btn-active">
                Save Row
              </button>
            </div>
          </form>
        </div>
      )}

      {showAddCompany && (
        <div className="modal-backdrop" onClick={() => setShowAddCompany(false)}>
          <form
            className="modal"
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => void handleCreateCompany(e)}
          >
            <div className="modal-title">Add Target Company</div>
            <div className="form-field">
              <label>Company Name</label>
              <input
                className="input"
                required
                value={newCompany.name}
                onChange={(e) => setNewCompany({ ...newCompany, name: e.target.value })}
                placeholder="e.g. Rahal Letterman Lanigan Racing"
              />
            </div>
            <div className="form-field">
              <label>Website URL</label>
              <input
                className="input"
                type="url"
                required
                value={newCompany.website_url}
                onChange={(e) => setNewCompany({ ...newCompany, website_url: e.target.value })}
                placeholder="https://www.rahal.com"
              />
            </div>
            <div className="form-field">
              <label>Careers URL (optional — auto-detected if blank)</label>
              <input
                className="input"
                type="url"
                value={newCompany.careers_url}
                onChange={(e) => setNewCompany({ ...newCompany, careers_url: e.target.value })}
                placeholder="https://www.rahal.com/careers"
              />
            </div>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={newCompany.is_racing}
                onChange={(e) => setNewCompany({ ...newCompany, is_racing: e.target.checked })}
              />
              Prioritize as Racing Company
            </label>
            <div className="modal-actions">
              <button type="button" className="btn" onClick={() => setShowAddCompany(false)}>
                Cancel
              </button>
              <button type="submit" className="btn btn-active">
                Add Company
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
