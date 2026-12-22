import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  MapPin, ShieldCheck, ArrowRight, Sprout, Lock,
  WifiOff, QrCode, TrendingUp, Users, CheckCircle2,
} from 'lucide-react';
import axiosClient from '../api/axiosClient';
import { FALLBACK_COUNTIES } from '../data/kenyaLocations';

export default function HomePage() {
  const [counties, setCounties] = useState(FALLBACK_COUNTIES);
  const [selectedCounty, setSelectedCounty] = useState('');
  const [listingType, setListingType] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    axiosClient.get('/locations/counties/')
      .then((res) => {
        if (Array.isArray(res.data) && res.data.length > 0) setCounties(res.data);
      })
      .catch(() => {});
  }, []);

  const handleQuickSearch = (e) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (selectedCounty) params.set('county', selectedCounty);
    if (listingType) params.set('listing_type', listingType);
    navigate(`/marketplace?${params.toString()}`);
  };

  return (
    <div style={{ display: 'grid', gap: '2.25rem' }}>
      <section className="sand-card" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.75rem', alignItems: 'center' }}>
        <div>
          <span className="pill pill-forest" style={{ marginBottom: '0.85rem' }}>
            <Sprout size={14} /> Direct Farm-to-Market • M-Pesa Escrow Protected
          </span>
          <h1 style={{ fontSize: '2.15rem', lineHeight: 1.18, color: '#1C241E', marginBottom: '0.85rem', fontWeight: 800 }}>
            Connecting Kenyan Farms Directly to Markets Across All 47 Counties.
          </h1>
          <p style={{ color: '#4A554E', fontSize: '1.02rem', lineHeight: 1.55, marginBottom: '1.35rem' }}>
            Eliminate exploitative middlemen, verify farm origins via batch QR codes, pool rural transport, and protect every shilling with M-Pesa escrow and 4-digit delivery OTPs.
          </p>

          <form onSubmit={handleQuickSearch} style={{
            background: '#EFECE4', padding: '0.9rem', borderRadius: 10, border: '1px solid #C8C1B4',
            display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '0.65rem',
          }}>
            <select className="input-field" value={selectedCounty} onChange={(e) => setSelectedCounty(e.target.value)}>
              <option value="">All 47 Counties</option>
              {counties.map((c) => (
                <option key={c.id} value={c.id}>{c.code} - {c.name}</option>
              ))}
            </select>

            <select className="input-field" value={listingType} onChange={(e) => setListingType(e.target.value)}>
              <option value="">All Categories</option>
              <option value="PRODUCE">Farm Produce</option>
              <option value="SURPLUS_FLASH">Zero-Waste Flash Deals</option>
              <option value="INPUT">Seeds & Fertilizers</option>
              <option value="EQUIPMENT">Equipment Rentals</option>
            </select>

            <button type="submit" className="btn-forest">
              <MapPin size={16} /> Find Local Stock
            </button>
          </form>
        </div>

        <div style={{ position: 'relative' }}>
          <img
            src="/images/buying.jpg"
            alt="Fresh Kenyan Agricultural Produce"
            style={{ width: '100%', height: 325, objectFit: 'cover', borderRadius: 12, border: '2px solid #D5D0C5' }}
          />
          <div style={{
            position: 'absolute', bottom: 14, left: 14, right: 14, background: 'rgba(28, 36, 30, 0.92)',
            color: '#F7F5EF', padding: '0.7rem 0.95rem', borderRadius: 8, display: 'flex',
            justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem',
          }}>
            <span><ShieldCheck size={16} color="#38BDF8" style={{ verticalAlign: 'middle', marginRight: 5 }} /> Batch QR Traceability & Blue Tick Verified</span>
            <Link to="/marketplace" style={{ color: '#FDE68A', fontWeight: 700, textDecoration: 'none' }}>Explore →</Link>
          </div>
        </div>
      </section>
      <section className="sand-card" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '1.5rem', alignItems: 'center' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
          <img src="/images/buying.jpg" alt="Direct Produce Buying" style={{ width: '100%', height: 220, objectFit: 'cover', borderRadius: 10 }} />
          <img src="/images/goods.jpg" alt="Farm Produce Transport" style={{ width: '100%', height: 220, objectFit: 'cover', borderRadius: 10 }} />
        </div>

        <div>
          <span className="pill pill-navy">Why Choose AGRICONNECT</span>
          <h2 style={{ fontSize: '1.55rem', margin: '0.45rem 0 0.85rem' }}>
            Built on Verified Identity, Fair Pricing & Offline Resilience
          </h2>

          <div style={{ display: 'grid', gap: '0.65rem', fontSize: '0.92rem' }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
              <CheckCircle2 size={18} color="#1F5136" style={{ flexShrink: 0, marginTop: 2 }} />
              <span>
                <strong>Verified Blue Tick Governance:</strong> Every farmer, buyer, transporter, and regional/county admin passes National ID/KYB checks before trading.
              </span>
            </div>

            <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
              <WifiOff size={18} color="#1F5136" style={{ flexShrink: 0, marginTop: 2 }} />
              <span>
                <strong>Rural Offline-First PWA:</strong> Queue orders, inspect cached price benchmarks, and verify 4-digit delivery OTPs even when mobile internet drops in rural farms.
              </span>
            </div>

            <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
              <CheckCircle2 size={18} color="#1F5136" style={{ flexShrink: 0, marginTop: 2 }} />
              <span>
                <strong>Universal Payout Routing:</strong> Whether a farmer uses personal M-Pesa, a cooperative Till, or a bank Paybill, escrow splits arrive automatically.
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.85rem', marginTop: '1.25rem', flexWrap: 'wrap' }}>
            <Link to="/register" className="btn-forest" style={{ textDecoration: 'none' }}>
              Get Started <ArrowRight size={16} />
            </Link>
            <Link to="/advisory" className="btn-sage" style={{ textDecoration: 'none' }}>
              View County Price Index
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
