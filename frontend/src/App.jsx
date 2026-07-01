import React, { useState, useEffect } from 'react';
import { 
  Inbox, 
  Plus, 
  Trash2, 
  Save, 
  CheckCircle2, 
  Clock, 
  Sparkles, 
  Database, 
  AlertCircle, 
  ChevronDown, 
  ChevronUp, 
  RefreshCw,
  Send,
  ArrowRight
} from 'lucide-react';

const API_BASE = 'http://127.0.0.1:8000/api';

const CATEGORIES = [
  "Billing & Payments",
  "Account Access",
  "Technical Support",
  "Product Features",
  "Shipping & Delivery"
];

function App() {
  const [tickets, setTickets] = useState([]);
  const [activeTicketId, setActiveTicketId] = useState(null);
  const [activeTicket, setActiveTicket] = useState(null);
  const [precedents, setPrecedents] = useState([]);
  const [expandedPrecedentId, setExpandedPrecedentId] = useState(null);
  
  // Form states for editing
  const [editedCategory, setEditedCategory] = useState('');
  const [editedReply, setEditedReply] = useState('');
  
  // Loading states
  const [loadingList, setLoadingList] = useState(false);
  const [loadingTriage, setLoadingTriage] = useState(false);
  const [savingStatus, setSavingStatus] = useState(false);
  
  // Modal & Simulation states
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');

  // Fetch all tickets on load
  const fetchTickets = async (selectFirst = false) => {
    setLoadingList(true);
    try {
      const res = await fetch(`${API_BASE}/tickets/incoming`);
      const data = await res.json();
      const list = data.tickets || [];
      setTickets(list);
      
      if (selectFirst && list.length > 0) {
        handleSelectTicket(list[0]);
      } else if (list.length === 0) {
        setActiveTicket(null);
        setActiveTicketId(null);
        setPrecedents([]);
      }
    } catch (err) {
      console.error("Error fetching tickets:", err);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    fetchTickets(true);
  }, []);

  // Keyboard navigation for scrolling through tickets with up/down arrows
  useEffect(() => {
    const handleKeyDown = (e) => {
      const activeEl = document.activeElement;
      if (activeEl && (activeEl.tagName === 'INPUT' || activeEl.tagName === 'TEXTAREA' || activeEl.tagName === 'SELECT')) {
        return;
      }
      if (tickets.length === 0) return;

      const currentIndex = tickets.findIndex(t => t.id === activeTicketId);
      
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        const nextIndex = currentIndex === -1 ? 0 : (currentIndex + 1) % tickets.length;
        handleSelectTicket(tickets[nextIndex]);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        const prevIndex = currentIndex === -1 ? tickets.length - 1 : (currentIndex - 1 + tickets.length) % tickets.length;
        handleSelectTicket(tickets[prevIndex]);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [tickets, activeTicketId]);

  // Handle ticket selection
  const handleSelectTicket = async (ticket) => {
    setActiveTicketId(ticket.id);
    setActiveTicket(ticket);
    setEditedCategory(ticket.suggested_category || '');
    setEditedReply(ticket.suggested_reply || '');
    setPrecedents([]);
    setExpandedPrecedentId(null);

    // Fetch similar past tickets
    try {
      const res = await fetch(`${API_BASE}/tickets/incoming/${ticket.id}/similar`);
      const data = await res.json();
      setPrecedents(data.similar_precedents || []);
      // Expand the first precedent by default if available
      if (data.similar_precedents && data.similar_precedents.length > 0) {
        setExpandedPrecedentId(data.similar_precedents[0].id);
      }
    } catch (err) {
      console.error("Error fetching precedents:", err);
    }
  };

  // Submit and Triage new ticket (Simulation)
  const handleTriageSubmit = async (e) => {
    e.preventDefault();
    if (!newTitle.trim() || !newDescription.trim()) return;

    setLoadingTriage(true);
    setShowCreateModal(false);

    try {
      const res = await fetch(`${API_BASE}/tickets/incoming`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitle, description: newDescription })
      });
      
      if (!res.ok) throw new Error("Triage request failed.");
      
      const data = await res.json();
      
      // Reset form
      setNewTitle('');
      setNewDescription('');
      
      // Refresh list and select the newly created ticket
      await fetchTickets(false);
      handleSelectTicket(data.ticket);
    } catch (err) {
      alert("Failed to triage ticket: " + err.message);
    } finally {
      setLoadingTriage(false);
    }
  };

  // Save changes locally in DB without resolving
  const handleSaveChanges = async () => {
    if (!activeTicket) return;
    setSavingStatus(true);
    try {
      await fetch(`${API_BASE}/tickets/incoming/${activeTicket.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          suggested_category: editedCategory,
          suggested_reply: editedReply
        })
      });
      
      // Refresh ticket details in the sidebar list
      setTickets(tickets.map(t => t.id === activeTicket.id ? { 
        ...t, 
        suggested_category: editedCategory, 
        suggested_reply: editedReply 
      } : t));
      
      setActiveTicket(prev => ({ 
        ...prev, 
        suggested_category: editedCategory, 
        suggested_reply: editedReply 
      }));
    } catch (err) {
      console.error("Error saving changes:", err);
    } finally {
      setSavingStatus(false);
    }
  };

  // Approve and Send (Resolves the ticket and removes it from the active queue)
  const handleApproveSend = async () => {
    if (!activeTicket) return;
    setSavingStatus(true);
    try {
      // First save any edits
      await fetch(`${API_BASE}/tickets/incoming/${activeTicket.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          suggested_category: editedCategory,
          suggested_reply: editedReply,
          status: 'resolved'
        })
      });
      
      // In a real system, this sends the email here. We simulate by deleting/resolving it from the queue
      await fetch(`${API_BASE}/tickets/incoming/${activeTicket.id}`, { method: 'DELETE' });
      
      // Refresh list
      await fetchTickets(true);
    } catch (err) {
      console.error("Error resolving ticket:", err);
    } finally {
      setSavingStatus(false);
    }
  };

  // Delete/Discard ticket
  const handleDeleteTicket = async () => {
    if (!activeTicket) return;
    if (!confirm("Are you sure you want to discard this ticket?")) return;
    setSavingStatus(true);
    try {
      await fetch(`${API_BASE}/tickets/incoming/${activeTicket.id}`, { method: 'DELETE' });
      await fetchTickets(true);
    } catch (err) {
      console.error("Error deleting ticket:", err);
    } finally {
      setSavingStatus(false);
    }
  };

  // Calculate status counts
  const totalCount = tickets.length;
  const pendingCount = tickets.filter(t => t.status === 'pending').length;

  return (
    <div className="dashboard-container">
      {/* 1. Header */}
      <header className="dashboard-header">
        <div className="logo-section">
          <div className="logo-icon">
            <Sparkles size={20} />
          </div>
          <span className="logo-text">
            Support Ticket <span className="gradient-text">Triage Engine</span>
          </span>
        </div>

        <div className="header-actions">
          <div className="stats-badge-container">
            <div className="stat-chip">
              <span className="stat-dot stat-dot-total"></span>
              <span>Queue Size: <strong>{totalCount}</strong></span>
            </div>
            <div className="stat-chip">
              <span className="stat-dot stat-dot-pending"></span>
              <span>Pending Review: <strong>{pendingCount}</strong></span>
            </div>
          </div>

          <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
            <Plus size={16} /> Simulate Ticket
          </button>
        </div>
      </header>

      {/* 2. Main Content Grid */}
      <main className="dashboard-content">
        {/* Sidebar Panel */}
        <div className="sidebar-panel">
          <div className="sidebar-header">
            <span className="sidebar-title">Incoming Tickets</span>
            <button className="btn-icon-only" onClick={() => fetchTickets(false)} title="Refresh list">
              <RefreshCw size={14} className={loadingList ? "spinner" : ""} />
            </button>
          </div>

          <div className="ticket-list">
            {loadingList && tickets.length === 0 ? (
              <div className="loader-container">
                <div className="spinner"></div>
                <p style={{ fontSize: '0.8rem' }}>Loading ticket queue...</p>
              </div>
            ) : tickets.length === 0 ? (
              <div className="empty-state">
                <Inbox size={32} className="empty-state-icon" />
                <p className="empty-state-text">No tickets pending triage.</p>
              </div>
            ) : (
              tickets.map(ticket => (
                <button
                  key={ticket.id}
                  className={`ticket-item ${activeTicketId === ticket.id ? 'active' : ''}`}
                  onClick={() => handleSelectTicket(ticket)}
                >
                  <div className="ticket-item-title">{ticket.title}</div>
                  <div className="ticket-item-desc">{ticket.description}</div>
                  <div className="ticket-meta">
                    <span className="badge badge-category">{ticket.suggested_category}</span>
                    <span className="badge badge-pending">
                      {ticket.status}
                    </span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Workspace Panel */}
        <div className="workspace-panel">
          {/* Editor Area (Left) */}
          <div className="editor-area">
            {loadingTriage ? (
              <div className="empty-state" style={{ height: '80%' }}>
                <div className="spinner" style={{ width: '48px', height: '48px', borderWidth: '4px' }}></div>
                <h3 style={{ marginTop: '1rem' }}>Triage Engine In Action</h3>
                <p style={{ color: 'var(--text-secondary)', maxWidth: '300px', fontSize: '0.85rem' }}>
                  Generating local embeddings, searching Supabase pgvector database, and drafting grounded reply using Cerebras...
                </p>
              </div>
            ) : activeTicket ? (
              <>
                <div className="glass-panel animate-fade-in">
                  <div className="inspector-header">
                    <div>
                      <h2 className="inspector-title">{activeTicket.title}</h2>
                      <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        Ticket ID: #{activeTicket.id} | Received: {new Date(activeTicket.created_at).toLocaleString()}
                      </p>
                    </div>
                    <span className="badge badge-pending">{activeTicket.status}</span>
                  </div>
                  <div className="inspector-desc">{activeTicket.description}</div>
                </div>

                <div className="glass-panel triage-form animate-fade-in" style={{ flex: 1 }}>
                  <div className="panel-title">
                    <Sparkles size={18} className="gradient-text" style={{ color: 'var(--accent-purple)' }} />
                    Suggested Resolution Draft (AI Generated)
                  </div>

                  <div className="form-group">
                    <label className="form-label">Suggested Category</label>
                    <select 
                      className="form-select"
                      value={editedCategory}
                      onChange={(e) => setEditedCategory(e.target.value)}
                    >
                      {CATEGORIES.map(cat => (
                        <option key={cat} value={cat}>{cat}</option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
                    <label className="form-label">Email Draft Reply</label>
                    <textarea 
                      className="form-textarea"
                      value={editedReply}
                      onChange={(e) => setEditedReply(e.target.value)}
                      placeholder="Suggested reply draft..."
                    />
                  </div>

                  <div className="form-actions">
                    <button 
                      className="btn btn-danger" 
                      onClick={handleDeleteTicket}
                      disabled={savingStatus}
                    >
                      <Trash2 size={16} /> Discard Ticket
                    </button>
                    <button 
                      className="btn btn-secondary" 
                      onClick={handleSaveChanges}
                      disabled={savingStatus}
                    >
                      <Save size={16} /> {savingStatus ? 'Saving...' : 'Save Draft'}
                    </button>
                    <button 
                      className="btn btn-primary" 
                      onClick={handleApproveSend}
                      disabled={savingStatus}
                    >
                      <Send size={16} /> Approve & Send
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <div className="empty-state">
                <Inbox size={48} className="empty-state-icon" style={{ color: 'var(--text-muted)' }} />
                <h3>No Ticket Selected</h3>
                <p className="empty-state-text" style={{ maxWidth: '300px' }}>
                  Select a ticket from the left sidebar or simulate a new ticket submission to start the triage pipeline.
                </p>
              </div>
            )}
          </div>

          {/* Precedents Area (Right) */}
          <div className="precedents-area">
            <div className="panel-title" style={{ marginBottom: '0.25rem' }}>
              <Database size={16} style={{ color: 'var(--accent-blue)' }} />
              Grounded Precedents
            </div>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '1rem', lineHeight: '1.4' }}>
              Top 5 closest matches found in Supabase database using cosine distance vector search.
            </p>

            <div className="precedent-list">
              {!activeTicket ? (
                <div className="empty-state" style={{ padding: '4rem 1rem' }}>
                  <p className="empty-state-text" style={{ fontSize: '0.8rem' }}>
                    Select a ticket to inspect vector search matches.
                  </p>
                </div>
              ) : precedents.length === 0 ? (
                <div className="loader-container">
                  <div className="spinner"></div>
                  <p style={{ fontSize: '0.75rem' }}>Querying similar tickets...</p>
                </div>
              ) : (
                precedents.map((prec, i) => {
                  const isExpanded = expandedPrecedentId === prec.id;
                  const similarityScore = Math.round((1 - parseFloat(prec.distance)) * 100);
                  
                  const getSimilarityClass = (score) => {
                    if (score >= 80) return 'similarity-high';
                    if (score >= 70) return 'similarity-mid';
                    return 'similarity-low';
                  };
                  
                  return (
                    <div key={prec.id} className="precedent-card">
                      <div 
                        className="precedent-header"
                        onClick={() => setExpandedPrecedentId(isExpanded ? null : prec.id)}
                      >
                        <div className="precedent-title-section">
                          <span className="precedent-title">{prec.title}</span>
                          <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>{prec.category}</span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <span className={`similarity-tag ${getSimilarityClass(similarityScore)}`}>
                            {similarityScore}% Match
                          </span>
                          {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                        </div>
                      </div>

                      {isExpanded && (
                        <div className="precedent-content">
                          <div>
                            <div className="precedent-section-title">Past Customer Issue</div>
                            <div className="precedent-description">{prec.description}</div>
                          </div>
                          <div>
                            <div className="precedent-section-title">Resolution Policy Applied</div>
                            <div className="precedent-resolution">{prec.resolution}</div>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </main>

      {/* 3. Simulate Ticket Modal */}
      {showCreateModal && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3 className="modal-title">Simulate Customer Ticket</h3>
              <button className="modal-close" onClick={() => setShowCreateModal(false)}>
                <ChevronDown size={20} />
              </button>
            </div>
            
            <form onSubmit={handleTriageSubmit} className="triage-form">
              <div className="form-group">
                <label className="form-label">Ticket Subject</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Broken screen upon delivery"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label">Ticket Description</label>
                <textarea 
                  className="form-textarea" 
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  placeholder="Describe the customer problem in detail..."
                  style={{ minHeight: '120px' }}
                  required
                />
              </div>

              <div className="form-actions" style={{ marginTop: '0.5rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Submit & Triage <ArrowRight size={16} />
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
