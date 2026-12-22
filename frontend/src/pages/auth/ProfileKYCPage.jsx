import { useState, useEffect } from 'react';
import { ShieldCheck, FileCheck, Camera, CheckCircle2, Clock, AlertTriangle } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { BlueTick } from '../../components/Navbar';

export default function ProfileKYCPage() {
  const { user, refreshProfile } = useAuth();
  const [counties, setCounties] = useState([]);
  const [subCounties, setSubCounties] = useState([]);
  const [kycStatusData, setKycStatusData] = useState(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const [kycForm, setKycForm] = useState({
    verification_type: 'KYC',
    national_id_or_passport: '',
    business_reg_number: '',
    kra_pin: '',
    applied_admin_role: 'NONE',
    target_region: '',
    target_county: '',
    target_sub_county: '',
  });
  const [idFront, setIdFront] = useState(null);
  const [selfie, setSelfie] = useState(null);
  const [supportDoc, setSupportDoc] = useState(null);

  const [roleForm, setRoleForm] = useState({
    bio: user?.bio || '',
    farm_name: '',
    primary_crops: 'Maize, Tomatoes',
    farm_location: '',
    farm_size: '2.0',
    business_name: '',
    business_type: 'Retailer',
    business_location: '',
    vehicle_type: 'PICKUP',
    vehicle_plate: '',
    vehicle_capacity: '1.5',
    license_number: '',
  });

  useEffect(() => {
    axiosClient.get('/locations/counties/').then((res) => setCounties(res.data)).catch(() => {});
    axiosClient.get('/users/kyc/').then((res) => setKycStatusData(res.data)).catch(() => {});
  }, []);

  const handleTargetCountyChange = (countyId) => {
    const c = counties.find((item) => String(item.id) === String(countyId));
    setKycForm({
      ...kycForm,
      target_county: countyId,
      target_region: c ? c.region : kycForm.target_region,
      target_sub_county: '',
    });
    if (countyId) {
      axiosClient.get(`/locations/sub-counties/?county=${countyId}`)
        .then((res) => setSubCounties(res.data))
        .catch(() => setSubCounties([]));
    }
  };

  const handlePhotoUpdate = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('profile_picture', file);
    await axiosClient.patch('/users/me/', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
    await refreshProfile();
    setMsg('Profile picture updated!');
  };

  const handleKYCSubmit = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    try {
      const fd = new FormData();
      Object.entries(kycForm).forEach(([k, v]) => {
        if (v) fd.append(k, v);
      });
      if (idFront) fd.append('id_front_image', idFront);
      if (selfie) fd.append('selfie_with_id', selfie);
      if (supportDoc) fd.append('supporting_document', supportDoc);

      const res = await axiosClient.post('/users/kyc/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setKycStatusData(res.data.data);
      await refreshProfile();
      setMsg(res.data.message);
    } catch (error) {
      setErr(error.response?.data ? JSON.stringify(error.response.data) : 'Failed to submit KYC.');
    }
  };

  const handleCompleteProfile = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    try {
      const payload = {
        ...roleForm,
        primary_crops: roleForm.primary_crops.split(',').map((s) => s.trim()).filter(Boolean),
      };
      const res = await axiosClient.post('/users/complete-profile/', payload);
      await refreshProfile();
      setMsg(res.data.message);
    } catch (error) {
      setErr(error.response?.data ? JSON.stringify(error.response.data) : 'Error saving profile.');
    }
  };

  if (!user) return null;

  return (
    <div style={{ display: 'grid', gap: '1.5rem', maxWidth: 880, margin: '0 auto' }}>
      <div className="civic-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <img
            src={user.profile_picture ? (user.profile_picture.startsWith('http') ? user.profile_picture : `http://127.0.0.1:8000${user.profile_picture}`) : '/images/farmer.jpg'}
            alt={user.full_name}
            style={{ width: 74, height: 74, borderRadius: '50%', objectFit: 'cover', border: '3px solid #1F5136' }}
          />
          <div>
            <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center' }}>
              {user.full_name}
              <BlueTick verified={user.has_blue_tick} size={22} />
            </h2>
            <p style={{ color: '#4A554E', fontSize: '0.9rem' }}>
              {user.email} • {user.phone_number} • <strong>{user.role.replace('_', ' ')}</strong>
            </p>
            <div style={{ marginTop: 6, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {user.kyc_status === 'APPROVED' && (
                <span className="pill pill-forest"><CheckCircle2 size={14} /> Verified Blue Tick Active</span>
              )}
              {user.kyc_status === 'PENDING' && (
                <span className="pill pill-amber"><Clock size={14} /> KYC Under Admin Review</span>
              )}
              {user.kyc_status === 'NOT_SUBMITTED' && (
                <span className="pill pill-terracotta"><AlertTriangle size={14} /> Unverified — Submit KYC/KYB Below</span>
              )}
              {user.kyc_status === 'REJECTED' && (
                <span className="pill pill-terracotta"><AlertTriangle size={14} /> KYC Rejected — Resubmit Below</span>
              )}
            </div>
          </div>
        </div>

        <label className="btn-sage" style={{ cursor: 'pointer', fontSize: '0.85rem' }}>
          <Camera size={16} /> Change Photo
          <input type="file" accept="image/*" hidden onChange={handlePhotoUpdate} />
        </label>
      </div>

      {msg && <div className="pill pill-forest" style={{ padding: '0.75rem', borderRadius: 8 }}>{msg}</div>}
      {err && <div className="pill pill-terracotta" style={{ padding: '0.75rem', borderRadius: 8 }}>{err}</div>}
      {user.kyc_status !== 'APPROVED' && (
        <div className="civic-card">
          <div className="civic-header">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <ShieldCheck size={20} /> Step 2: KYC / KYB Verification & Admin Role Application
            </h3>
            <p style={{ fontSize: '0.85rem', opacity: 0.9, marginTop: 3 }}>
              Upload your National ID/Passport (and Business Permit/Logbook or Admin Appointment Credentials) to earn your Verified Blue Tick.
            </p>
          </div>

          {kycStatusData?.rejection_reason && (
            <div className="pill pill-terracotta" style={{ padding: '0.65rem', borderRadius: 8, marginBottom: '1rem' }}>
              Rejection Reason: {kycStatusData.rejection_reason}
            </div>
          )}

          <form onSubmit={handleKYCSubmit} className="form-grid">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.9rem' }}>
              <div>
                <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Verification Type *</label>
                <select
                  className="input-field"
                  value={kycForm.verification_type}
                  onChange={(e) => setKycForm({ ...kycForm, verification_type: e.target.value })}
                >
                  <option value="KYC">Individual KYC (Farmer / Transporter / Admin)</option>
                  <option value="KYB">Business KYB (Hotel / Co-op / Retailer / Agrovet)</option>
                </select>
              </div>

              <div>
                <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>National ID / Passport Number *</label>
                <input
                  className="input-field"
                  required
                  value={kycForm.national_id_or_passport}
                  onChange={(e) => setKycForm({ ...kycForm, national_id_or_passport: e.target.value })}
                />
              </div>

              <div>
                <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Apply for Admin Role (Optional)</label>
                <select
                  className="input-field"
                  value={kycForm.applied_admin_role}
                  onChange={(e) => setKycForm({ ...kycForm, applied_admin_role: e.target.value })}
                >
                  <option value="NONE">Standard User (Not Applying for Admin)</option>
                  <option value="SUBCOUNTY_ADMIN">Sub-County Admin (Requires Super Admin Approval)</option>
                  <option value="COUNTY_ADMIN">County Admin (Requires Super Admin Approval)</option>
                  <option value="REGIONAL_ADMIN">Regional Admin (Requires Super Admin Approval)</option>
                </select>
              </div>
            </div>

            {kycForm.applied_admin_role !== 'NONE' && (
              <div style={{ background: '#DCE5F2', padding: '0.9rem', borderRadius: 8, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.8rem' }}>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Target Region</label>
                  <input
                    className="input-field"
                    placeholder="e.g., Nyanza, Rift Valley, Coast"
                    value={kycForm.target_region}
                    onChange={(e) => setKycForm({ ...kycForm, target_region: e.target.value })}
                  />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Target County</label>
                  <select
                    className="input-field"
                    value={kycForm.target_county}
                    onChange={(e) => handleTargetCountyChange(e.target.value)}
                  >
                    <option value="">Select County</option>
                    {counties.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Target Sub-County</label>
                  <select
                    className="input-field"
                    value={kycForm.target_sub_county}
                    onChange={(e) => setKycForm({ ...kycForm, target_sub_county: e.target.value })}
                  >
                    <option value="">Select Sub-County</option>
                    {subCounties.map((sc) => (
                      <option key={sc.id} value={sc.id}>{sc.name}</option>
                    ))}
                  </select>
                </div>
              </div>
            )}

            {kycForm.verification_type === 'KYB' && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.9rem' }}>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Business Registration Number</label>
                  <input
                    className="input-field"
                    value={kycForm.business_reg_number}
                    onChange={(e) => setKycForm({ ...kycForm, business_reg_number: e.target.value })}
                  />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>KRA PIN</label>
                  <input
                    className="input-field"
                    value={kycForm.kra_pin}
                    onChange={(e) => setKycForm({ ...kycForm, kra_pin: e.target.value })}
                  />
                </div>
              </div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '0.9rem' }}>
              <div>
                <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>National ID / Passport Front Photo *</label>
                <input type="file" accept="image/*" required className="input-field" onChange={(e) => setIdFront(e.target.files[0])} />
              </div>
              <div>
                <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Selfie Holding ID</label>
                <input type="file" accept="image/*" className="input-field" onChange={(e) => setSelfie(e.target.files[0])} />
              </div>
              <div>
                <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Supporting Doc (Permit / Logbook / Admin Letter)</label>
                <input type="file" className="input-field" onChange={(e) => setSupportDoc(e.target.files[0])} />
              </div>
            </div>

            <button type="submit" className="btn-forest">
              Submit KYC / KYB for Verification
            </button>
          </form>
        </div>
      )}

      <div className="sand-card" style={{ opacity: user.kyc_status === 'APPROVED' ? 1 : 0.6 }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: '0.5rem' }}>
          <FileCheck size={20} color="#1F5136" /> Step 3: Complete Operational Profile
        </h3>
        {user.kyc_status !== 'APPROVED' ? (
          <p style={{ color: '#8F381E', fontWeight: 600, fontSize: '0.9rem' }}>
            Locked until your KYC/KYB verification is approved and your Blue Tick is active.
          </p>
        ) : (
          <form onSubmit={handleCompleteProfile} className="form-grid" style={{ marginTop: '0.9rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Public Bio / Farm or Business Summary</label>
              <textarea
                className="input-field"
                rows={2}
                value={roleForm.bio}
                onChange={(e) => setRoleForm({ ...roleForm, bio: e.target.value })}
              />
            </div>

            {user.role === 'FARMER' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.9rem' }}>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Farm Name *</label>
                  <input className="input-field" required value={roleForm.farm_name} onChange={(e) => setRoleForm({ ...roleForm, farm_name: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Primary Crops (comma separated) *</label>
                  <input className="input-field" required value={roleForm.primary_crops} onChange={(e) => setRoleForm({ ...roleForm, primary_crops: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Farm Location / Ward *</label>
                  <input className="input-field" required value={roleForm.farm_location} onChange={(e) => setRoleForm({ ...roleForm, farm_location: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Farm Size (Acres) *</label>
                  <input type="number" step="0.1" className="input-field" required value={roleForm.farm_size} onChange={(e) => setRoleForm({ ...roleForm, farm_size: e.target.value })} />
                </div>
              </div>
            )}

            {user.role === 'BUYER' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.9rem' }}>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Business / Organization Name *</label>
                  <input className="input-field" required value={roleForm.business_name} onChange={(e) => setRoleForm({ ...roleForm, business_name: e.target.value })} />
                </div>
                <div>                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Business Type *</label>
                  <input className="input-field" required value={roleForm.business_type} onChange={(e) => setRoleForm({ ...roleForm, business_type: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Delivery Hub / Location *</label>
                  <input className="input-field" required value={roleForm.business_location} onChange={(e) => setRoleForm({ ...roleForm, business_location: e.target.value })} />
                </div>
              </div>
            )}

            {user.role === 'TRANSPORTER' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.9rem' }}>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Vehicle Type *</label>
                  <select className="input-field" value={roleForm.vehicle_type} onChange={(e) => setRoleForm({ ...roleForm, vehicle_type: e.target.value })}>
                    <option value="PICKUP">Pickup</option>
                    <option value="VAN">Van</option>
                    <option value="LORRY">Lorry</option>
                    <option value="TRUCK">Truck</option>
                    <option value="REFRIGERATED">Refrigerated Truck</option>
                    <option value="MOTORCYCLE">Motorcycle</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Vehicle Plate Number *</label>
                  <input className="input-field" required placeholder="e.g., KDK 123A" value={roleForm.vehicle_plate} onChange={(e) => setRoleForm({ ...roleForm, vehicle_plate: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Capacity (Tons) *</label>
                  <input type="number" step="0.1" className="input-field" required value={roleForm.vehicle_capacity} onChange={(e) => setRoleForm({ ...roleForm, vehicle_capacity: e.target.value })} />
                </div>
                <div>
                  <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Driving / NTSA License Number *</label>
                  <input className="input-field" required value={roleForm.license_number} onChange={(e) => setRoleForm({ ...roleForm, license_number: e.target.value })} />
                </div>
              </div>
            )}

            <button type="submit" className="btn-forest">Save & Complete Profile</button>
          </form>
        )}
      </div>
    </div>
  );
}