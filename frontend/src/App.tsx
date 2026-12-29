import { useEffect, useState } from "react";
import {
  deleteJob,
  discoverWebJobs,
  fetchJobs,
  fetchSummary,
  scanAllCompanies,
  seedCompanies,
  updateJob,
} from "./api";
import { CityFilter } from "./components/CityFilter";
import { Filters } from "./components/Filters";
import { SortControl, type SortOrder } from "./components/SortControl";
import type { JobPosting, JobStatus, SummaryResponse } from "./types";

const TABS: { key: JobStatus; label: string }[] = [
  { key: "apply", label: "Apply" },
  { key: "in_progress", label: "In Progress" },
  { key: "done", label: "Done" },
];

type EditableField = "company_name" | "role" | "location" | "apply_url";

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
  const [cities, setCities] = useState("");
  const [sort, setSort] = useState<SortOrder>("newest");
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string>("Ready");

  async function loadData(tab = activeTab) {
    setLoading(true);
    try {
      const [jobList, sum] = await Promise.all([
        fetchJobs({ status: tab, racingOnly, earlyOnly, q: "", cities, sort }),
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
  }, [activeTab, racingOnly, earlyOnly, cities, sort]);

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

  async function handleRefresh() {
    setScanning(true);
    setStatusMessage("Refreshing jobs from web feeds and company career pages...");
    try {
      await seedCompanies();
      const [webRes, scanRes] = await Promise.all([
        discoverWebJobs({
          mode: earlyOnly ? "internships" : "all",
          limit: 80,
        }),
        scanAllCompanies({
          racing_only: racingOnly,
          only_intern_or_new_grad: earlyOnly,
        }),
      ]);
      const companyCreated = scanRes.results.reduce((acc, r) => acc + r.created, 0);
      const totalCreated = webRes.created + companyCreated;
      setStatusMessage(
        `Refresh complete: +${totalCreated} new jobs (${webRes.created} web, ${companyCreated} company sites).`
      );
      await loadData(activeTab);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setScanning(false);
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
          <button
            className="btn"
            disabled={scanning}
            onClick={() => void handleRefresh()}
          >
            {scanning ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </header>

      {selectedJob && (
        <div className="action-bar">
          <div className="action-group">
            <span className="action-label">
              Selected: {selectedJob.company_name} — {selectedJob.role}
            </span>
          </div>
          <div className="action-group">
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
          </div>
        </div>
      )}

      <main className="sheet-wrapper">
        <table className="excel-table">
          <thead>
            <tr>
              <th className="col-company">Company</th>
              <th className="col-role">
                <div className="th-stack">
                  <span>Role</span>
                  <Filters
                    racingOnly={racingOnly}
                    onToggleRacing={() => setRacingOnly((v) => !v)}
                    earlyOnly={earlyOnly}
                    onToggleEarly={() => setEarlyOnly((v) => !v)}
                  />
                </div>
              </th>
              <th className="col-city">
                <div className="th-stack">
                  <span>City</span>
                  <CityFilter cities={cities} onCitiesChange={setCities} />
                </div>
              </th>
              <th className="col-date">
                <div className="th-stack">
                  <span>Date Posted</span>
                  <SortControl sort={sort} onSortChange={setSort} />
                </div>
              </th>
              <th className="col-link">Apply Link</th>
            </tr>
          </thead>
          <tbody>
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={5} className="empty-cell">
                  {loading
                    ? "Loading..."
                    : 'No rows in this sheet yet. Click "Refresh" to populate listings.'}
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
                      className="col-city"
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        setEditingCell({
                          id: job.id,
                          field: "location",
                          value: job.location,
                        });
                      }}
                    >
                      {editingCell?.id === job.id && editingCell.field === "location" ? (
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
                        job.location || "—"
                      )}
                    </td>

                    <td className="col-date">
                      {new Date(job.posted_at ?? job.created_at).toLocaleDateString("en-US", {
                        month: "short",
                        day: "numeric",
                        year: "numeric",
                      })}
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
    </div>
  );
}
