import { useState, useEffect } from 'react';
import {
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  FileText,
  Users,
  Megaphone,
} from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { BlueTick } from '../../components/Navbar';

export default function AdminPortalPage() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [activeTab, setActiveTab] = useState('users_kyc');
  const [kycQueue, setKycQueue] = useState([]);
  const [adminAppsQueue, setAdminAppsQueue] = useState([]);
  const [disputes, setDisputes] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [broadcastTitle, setBroadcastTitle] = useState('');
  const [broadcastMsg, setBroadcastMsg] = useState('');
  const [feedback, setFeedback] = useState('');

  const loadDashboardData = async () => {
    try {
      const [ovRes, kycRes, dispRes, logRes] = await Promise.all([
        axiosClient.get('/dashboard/overview/'),
        axiosClient.get('/dashboard/kyc-queue/?type=users'),
        axiosClient.get('/dashboard/disputes/'),
        axiosClient.get('/dashboard/audit-logs/'),
      ]);
      setOverview(ovRes.data);
      setKycQueue(kycRes.data);
      setDisputes(dispRes.data);
      setAuditLogs(logRes.data);

      if (user?.role === 'SUPER_ADMIN') {
        const adminAppsRes = await axiosClient.get('/dashboard/kyc-queue/?type=admin_applications');
        setAdminAppsQueue(adminAppsRes.data);
      }
    } catch {
      setFeedback('Unable to load admin data. Ensure your admin KYC is approved.');
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  const handleKYCReview = async (kycId, decision) => {
    let rejection_reason = '';
    if (decision === 'REJECTED') {
      rejection_reason = window.prompt('Enter rejection reason for the applicant:');
      if (!rejection_reason) return;
    }
    try {
      const res = await axiosClient.post(`/dashboard/kyc-review/${kycId}/`, {
        decision,
        rejection_reason,
      });
      setFeedback(res.data.message);
      loadDashboardData();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Review action failed.');
    }
  };

  const handleDisputeAction = async (ticketId, status) => {
    const resolution_notes = window.prompt(`Enter notes for ${status}:`) || '';
    try {
      await axiosClient.post(`/dashboard/disputes/${ticketId}/action/`, {
        status,
        resolution_notes,
      });
      setFeedback(`Dispute updated to ${status}.`);
      loadDashboardData();
    } catch {
      setFeedback('Failed to update dispute.');
    }
  };

  const handlePublishBroadcast = async (e) => {
    e.preventDefault();
    try {
      const scopeMap = {
        SUPER_ADMIN: 'NATIONAL',
        REGIONAL_ADMIN: 'REGIONAL',
        COUNTY_ADMIN: 'COUNTY',
        SUBCOUNTY_ADMIN: 'SUBCOUNTY',
      };
      await axiosClient.post('/dashboard/broadcasts/', {
        scope: scopeMap[user.role] || 'COUNTY',
        target_region: user.region || '',
        target_county: user.county || null,
        target_sub_county: user.sub_county || null,
        title: broadcastTitle,
        message: broadcastMsg,
      });
      setBroadcastTitle('');
      setBroadcastMsg('');
      setFeedback('Regional advisory broadcast published successfully.');
    } catch {
      setFeedback('Failed to publish broadcast.');
    }
  };

  if (!overview) {
    return <div className="civic-card">Loading Admin Command Center...</div>;
  }

  const { admin_profile, metrics } = overview;

  return (
    <div style={{ display: 'grid', gap: '1.5rem' }}>
      <div className="civic-card">
        <div
          className="civic-header"
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '1rem',
            marginBottom: 0,
          }}
        >
          <div>
            <span className="pill pill-navy" style={{ marginBottom: 6 }}>
              <ShieldCheck size={14} /> {admin_profile.role.replace('_', ' ')} PORTAL
            </span>
            <h2 style={{ fontSize: '1.45rem', display: 'flex', alignItems: 'center' }}>
              {admin_profile.full_name}
              <BlueTick verified={admin_profile.has_blue_tick} size={20} />
            </h2>
            <p style={{ fontSize: '0.88rem', opacity: 0.92, marginTop: 4 }}>
              Jurisdiction Scope:{' '}
              <strong>
                {admin_profile.role === 'SUPER_ADMIN'
                  ? 'National (All 47 Counties)'
                  : [
                      admin_profile.jurisdiction.region,
                      admin_profile.jurisdiction.county,
                      admin_profile.jurisdiction.sub_county,
                    ]
                      .filter(Boolean)
                      .join(' -> ')}
              </strong>
            </p>
          </div>
        </div>
      </div>

      {feedback && (
        <div className="pill pill-forest" style={{ padding: '0.75rem 1rem', borderRadius: 8 }}>
          {feedback}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(195px, 1fr))', gap: '1rem' }}>
        <div className="slate-ops-card">
          <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 600 }}>Jurisdiction Users</div>
          <div className="tabular-nums" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#1C241E' }}>
            {metrics.total_users}
          </div>
          <small style={{ color: '#1F5136', fontWeight: 600 }}>
            {metrics.verified_blue_tick_users} Blue Tick Verified
          </small>
        </div>

        <div className="slate-ops-card">
          <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 600 }}>Active Listings</div>
          <div className="tabular-nums" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#1F5136' }}>
            {metrics.active_listings}
          </div>
          <small style={{ color: '#4A554E' }}>
            {metrics.farmers_count} Farmers • {metrics.buyers_count} Buyers
          </small>
        </div>

        <div className="slate-ops-card">
          <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 600 }}>Escrow GMV (KES)</div>
          <div className="tabular-nums" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#1B365D' }}>
            {Number(metrics.gross_merchandise_value).toLocaleString()}
          </div>
          <small style={{ color: '#4A554E' }}>{metrics.total_orders} Total Orders</small>
        </div>

        <div className="slate-ops-card">
          <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 600 }}>Pending Reviews</div>
          <div className="tabular-nums" style={{ fontSize: '1.75rem', fontWeight: 800, color: '#C45B3A' }}>
            {metrics.pending_kyc_kyb_reviews}
          </div>
          <small style={{ color: '#8F381E', fontWeight: 600 }}>{metrics.open_disputes} Open Disputes</small>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
        <button className={activeTab === 'users_kyc' ? 'btn-forest' : 'btn-sage'} onClick={() => setActiveTab('users_kyc')}>
          <Users size={16} /> User KYC/KYB Queue ({kycQueue.length})
        </button>

        {user?.role === 'SUPER_ADMIN' && (
          <button className={activeTab === 'admin_apps' ? 'btn-forest' : 'btn-sage'} onClick={() => setActiveTab('admin_apps')}>
            <ShieldCheck size={16} /> Admin Role Applications ({adminAppsQueue.length})
          </button>
        )}

        <button className={activeTab === 'disputes' ? 'btn-forest' : 'btn-sage'} onClick={() => setActiveTab('disputes')}>
          <AlertTriangle size={16} /> Disputes ({disputes.length})
        </button>

        <button className={activeTab === 'broadcast' ? 'btn-forest' : 'btn-sage'} onClick={() => setActiveTab('broadcast')}>
          <Megaphone size={16} /> Publish Advisory
        </button>

        <button className={activeTab === 'audit' ? 'btn-forest' : 'btn-sage'} onClick={() => setActiveTab('audit')}>
          <FileText size={16} /> Audit Logs
        </button>
      </div>
            {activeTab === 'users_kyc' && (
        <div className="civic-card" style={{ display: 'grid', gap: '1rem' }}>
          <h3>Pending User KYC/KYB Verifications (Grants Verified Blue Tick)</h3>
          {kycQueue.length === 0 ? (
            <p style={{ color: '#4A554E' }}>No pending user KYC submissions in your jurisdiction.</p>
          ) : (
            kycQueue.map((item) => (
              <div key={item.id} className="sand-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <strong>{item.applicant_name}</strong> ({item.applicant_role}) •{' '}
                  <span className="pill pill-navy">{item.verification_type}</span>
                  <div style={{ fontSize: '0.88rem', color: '#4A554E', marginTop: 4 }}>
                    ID/Passport: <strong>{item.national_id_or_passport}</strong> • Phone: {item.applicant_phone}
                  </div>
                  <div style={{ marginTop: 6, display: 'flex', gap: 12, fontSize: '0.85rem' }}>
                    {item.id_front_image && (
                      <a href={item.id_front_image} target="_blank" rel="noreferrer">View ID Photo</a>
                    )}
                    {item.selfie_with_id && (
                      <a href={item.selfie_with_id} target="_blank" rel="noreferrer">View Selfie</a>
                    )}
                    {item.supporting_document && (
                      <a href={item.supporting_document} target="_blank" rel="noreferrer">View Permit/Doc</a>
                    )}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '0.6rem' }}>
                  <button className="btn-forest" onClick={() => handleKYCReview(item.id, 'APPROVED')}>
                    <CheckCircle size={16} /> Approve & Grant Blue Tick
                  </button>
                  <button className="btn-terracotta" onClick={() => handleKYCReview(item.id, 'REJECTED')}>
                    <XCircle size={16} /> Reject
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'admin_apps' && user?.role === 'SUPER_ADMIN' && (
        <div className="civic-card" style={{ display: 'grid', gap: '1rem' }}>
          <h3>Regional, County & Sub-County Admin Applications (Super Admin Only)</h3>
          {adminAppsQueue.length === 0 ? (
            <p style={{ color: '#4A554E' }}>No pending admin role applications.</p>
          ) : (
            adminAppsQueue.map((app) => (
              <div key={app.id} className="sand-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <strong>{app.applicant_name}</strong> -&gt; Applying for{' '}
                  <span className="pill pill-navy">{app.applied_admin_role}</span>
                  <div style={{ fontSize: '0.88rem', color: '#4A554E', marginTop: 4 }}>
                    Target Jurisdiction:{' '}
                    <strong>
                      {[app.target_region, app.target_county_name, app.target_sub_county_name]
                        .filter(Boolean)
                        .join(' -> ')}
                    </strong>
                  </div>
                  <div style={{ marginTop: 6, display: 'flex', gap: 12, fontSize: '0.85rem' }}>
                    {app.id_front_image && (
                      <a href={app.id_front_image} target="_blank" rel="noreferrer">View National ID</a>
                    )}
                    {app.supporting_document && (
                      <a href={app.supporting_document} target="_blank" rel="noreferrer">View Appointment Credential</a>
                    )}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '0.6rem' }}>
                  <button className="btn-forest" onClick={() => handleKYCReview(app.id, 'APPROVED')}>
                    <CheckCircle size={16} /> Approve Admin Role
                  </button>
                  <button className="btn-terracotta" onClick={() => handleKYCReview(app.id, 'REJECTED')}>
                    <XCircle size={16} /> Reject
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'disputes' && (
        <div className="civic-card" style={{ display: 'grid', gap: '1rem' }}>
          <h3>Jurisdiction Order & Escrow Disputes</h3>
          {disputes.length === 0 ? (
            <p style={{ color: '#4A554E' }}>No disputes recorded in your area.</p>
          ) : (
            disputes.map((d) => (
              <div key={d.id} className="sand-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <strong>{d.ticket_number} • Order {d.order_number}</strong>
                  <span className="pill pill-terracotta">{d.status}</span>
                </div>
                <p style={{ margin: '0.5rem 0', fontSize: '0.92rem' }}>{d.description}</p>
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.75rem' }}>
                  <button className="btn-sage" onClick={() => handleDisputeAction(d.id, 'ESCALATED_REGIONAL')}>
                    Escalate Regional
                  </button>
                  <button className="btn-forest" onClick={() => handleDisputeAction(d.id, 'RESOLVED_RELEASE_SELLER')}>
                    Release to Farmer
                  </button>
                  <button className="btn-terracotta" onClick={() => handleDisputeAction(d.id, 'RESOLVED_REFUND_BUYER')}>
                    Refund Buyer
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'broadcast' && (
        <form onSubmit={handlePublishBroadcast} className="civic-card form-grid">
          <h3>Publish Official Jurisdiction Advisory / Market Alert</h3>
          <input
            className="input-field"
            required
            placeholder="Alert Title (e.g., Oyugis & Rodi Kopany Market Day Schedule Update)"
            value={broadcastTitle}
            onChange={(e) => setBroadcastTitle(e.target.value)}
          />
          <textarea
            className="input-field"
            rows={3}
            required
            placeholder="Write official notice for farmers, buyers, and transporters in your jurisdiction..."
            value={broadcastMsg}
            onChange={(e) => setBroadcastMsg(e.target.value)}
          />
          <button type="submit" className="btn-forest" style={{ width: 'fit-content' }}>
            <Megaphone size={16} /> Publish Notice
          </button>
        </form>
      )}

      {activeTab === 'audit' && (
        <div className="civic-card" style={{ display: 'grid', gap: '0.75rem' }}>
          <h3>Admin Action Audit Trail</h3>
          {auditLogs.length === 0 ? (
            <p style={{ color: '#4A554E' }}>No audit log records yet.</p>
          ) : (
            auditLogs.map((log) => (
              <div key={log.id} className="slate-ops-card" style={{ padding: '0.85rem' }}>
                <strong>[{log.admin_role}] {log.admin_name}</strong> —{' '}
                <span className="pill pill-navy">{log.action_type}</span>
                <div style={{ fontSize: '0.85rem', color: '#4A554E', marginTop: 4 }}>
                  Target: {log.target_user_name || log.target_reference} • Notes: {log.notes}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
