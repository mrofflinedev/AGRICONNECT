import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { UserPlus, ShieldCheck, AlertCircle } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { FALLBACK_COUNTIES, FALLBACK_SUBCOUNTIES_BY_COUNTY } from '../../data/kenyaLocations';

export default function RegisterPage() {
  const navigate = useNavigate();
  const [counties, setCounties] = useState(FALLBACK_COUNTIES);
  const [subCounties, setSubCounties] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [formData, setFormData] = useState({
    username: '',
    email: '',
    phone_number: '',
    role: 'FARMER',
    county: '',
    sub_county: '',
    payout_method: 'MPESA_PHONE',
    payout_account: '',
    password: '',
    password2: '',
  });

  useEffect(() => {
    axiosClient.get('/locations/counties/')
      .then((res) => {
        if (Array.isArray(res.data) && res.data.length > 0) setCounties(res.data);
      })
      .catch(() => {});
  }, []);

  const handleCountyChange = (countyId) => {
    setFormData({ ...formData, county: countyId, sub_county: '' });
    if (!countyId) {
      setSubCounties([]);
      return;
    }
    const matched = counties.find((c) => String(c.id) === String(countyId));
    setSubCounties(matched ? (FALLBACK_SUBCOUNTIES_BY_COUNTY[matched.name] || []) : []);

    axiosClient.get(`/locations/sub-counties/?county=${countyId}`)
      .then((res) => {
        if (Array.isArray(res.data) && res.data.length > 0) setSubCounties(res.data);
      })
      .catch(() => {});
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (formData.password !== formData.password2) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      await axiosClient.post('/auth/register/', formData);
      navigate('/login');
    } catch (err) {
      const data = err.response?.data;
      if (data && typeof data === 'object') {
        const firstKey = Object.keys(data)[0];
        const msg = Array.isArray(data[firstKey]) ? data[firstKey][0] : String(data[firstKey]);
        setError(`${firstKey}: ${msg}`);
      } else {
        setError('Registration failed. Please check your details and try again.');
      }
    } finally {
      setLoading(false);
    }
  };
  return (
    <div style={{ maxWidth: 640, margin: '1rem auto' }}>
      <div className="civic-card">
        <div className="civic-header">
          <span className="pill pill-forest" style={{ marginBottom: '0.5rem' }}>
            <ShieldCheck size={14} /> KYC & M-Pesa Escrow Ready Onboarding
          </span>
          <h2 style={{ fontSize: '1.55rem', marginTop: 4 }}>Create Your AgriConnect Account</h2>
          <p style={{ fontSize: '0.88rem', opacity: 0.9, marginTop: 4 }}>
            Join verified farmers, buyers, transporters, and agrovets across all 47 Kenyan counties.
          </p>
        </div>

        {error && (
          <div className="pill pill-terracotta" style={{ padding: '0.75rem 1rem', borderRadius: 8, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <AlertCircle size={16} /> {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="form-grid">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Full Name / Business Username *</label>
              <input
                className="input-field"
                required
                placeholder="e.g., Otieno_Farms"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              />
            </div>

            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Account Role *</label>
              <select
                className="input-field"
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
              >
                <option value="FARMER">Farmer / Producer / Cooperative</option>
                <option value="BUYER">Buyer (Household / Hotel / Retailer)</option>
                <option value="TRANSPORTER">Transporter / Logistics Fleet</option>
                <option value="AGROVET">Agrovet / Input & Equipment Supplier</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Email Address *</label>
              <input
                type="email"
                className="input-field"
                required
                placeholder="you@example.com"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              />
            </div>

            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>M-Pesa Phone Number *</label>
              <input
                className="input-field"
                required
                placeholder="2547XXXXXXXX"
                value={formData.phone_number}
                onChange={(e) => setFormData({ ...formData, phone_number: e.target.value })}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Home / Operations County *</label>
              <select
                className="input-field"
                required
                value={formData.county}
                onChange={(e) => handleCountyChange(e.target.value)}
              >
                <option value="">Select County (47 Available)</option>
                {counties.map((c) => (
                  <option key={c.id} value={c.id}>{c.code} - {c.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Sub-County *</label>
              <select
                className="input-field"
                required
                disabled={!formData.county}
                value={formData.sub_county}
                onChange={(e) => setFormData({ ...formData, sub_county: e.target.value })}
              >
                <option value="">{formData.county ? 'Select Sub-County' : 'Select County First'}</option>
                {subCounties.map((sc) => (
                  <option key={sc.id} value={sc.id}>{sc.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Escrow Payout Channel</label>
              <select
                className="input-field"
                value={formData.payout_method}
                onChange={(e) => setFormData({ ...formData, payout_method: e.target.value })}
              >
                <option value="MPESA_PHONE">M-Pesa Personal Phone</option>
                <option value="MPESA_TILL">M-Pesa Buy Goods Till</option>
                <option value="MPESA_PAYBILL">M-Pesa Paybill + Account</option>
                <option value="BANK_TRANSFER">Bank Account Settlement</option>
              </select>
            </div>

            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Payout Number / Till / Account</label>
              <input
                className="input-field"
                placeholder="e.g., 254712345678 or Till 512345"
                value={formData.payout_account}
                onChange={(e) => setFormData({ ...formData, payout_account: e.target.value })}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Password *</label>
              <input
                type="password"
                className="input-field"
                required
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              />
            </div>

            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Confirm Password *</label>
              <input
                type="password"
                className="input-field"
                required
                value={formData.password2}
                onChange={(e) => setFormData({ ...formData, password2: e.target.value })}
              />
            </div>
          </div>

          <button type="submit" className="btn-forest" disabled={loading} style={{ width: '100%', justifyContent: 'center', marginTop: '0.5rem' }}>
            <UserPlus size={17} /> {loading ? 'Creating Account...' : 'Create AgriConnect Account'}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: '1rem', fontSize: '0.9rem', color: '#4A554E' }}>
          Already verified on AgriConnect? <Link to="/login" style={{ color: '#1F5136', fontWeight: 700 }}>Sign In</Link>
        </p>
      </div>
    </div>
  );
}
