import { useState, useEffect } from 'react';
import { TrendingUp, ScanLine, Upload, BookOpen } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';

export default function AdvisoryPage() {
  const { user } = useAuth();
  const [benchmarks, setBenchmarks] = useState([]);
  const [scans, setScans] = useState([]);
  const [posts, setPosts] = useState([]);
  const [cropName, setCropName] = useState('Tomatoes');
  const [leafFile, setLeafFile] = useState(null);
  const [scanFeedback, setScanFeedback] = useState('');

  const loadAdvisory = async () => {
    try {
      const [priceRes, postRes] = await Promise.all([
        axiosClient.get('/advisory/price-heatmap/'),
        axiosClient.get('/advisory/posts/'),
      ]);
      setBenchmarks(priceRes.data);
      setPosts(postRes.data);
      localStorage.setItem('cached_prices', JSON.stringify(priceRes.data));

      if (user) {
        const scanRes = await axiosClient.get('/advisory/disease-scanner/');
        setScans(scanRes.data);
      }
    } catch {
      const cached = localStorage.getItem('cached_prices');
      if (cached) setBenchmarks(JSON.parse(cached));
    }
  };

  useEffect(() => {
    loadAdvisory();
  }, [user]);

  const handleLeafScan = async (e) => {
    e.preventDefault();
    if (!leafFile) return;
    try {
      const fd = new FormData();
      fd.append('crop_name', cropName);
      fd.append('leaf_image', leafFile);
      await axiosClient.post('/advisory/disease-scanner/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setLeafFile(null);
      setScanFeedback('Leaf scanned! Review diagnosis and treatment steps below.');
      loadAdvisory();
    } catch {
      setScanFeedback('Please sign in as a farmer to run crop disease scans.');
    }
  };

  return (
    <div style={{ display: 'grid', gap: '1.5rem' }}>
      {/* Visual Hero Banner Using farmer.jpg & agriculturalproducts.jpg */}
      <div className="slate-ops-card" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1.25rem', alignItems: 'center' }}>
        <div>
          <span className="pill pill-forest"><TrendingUp size={14} /> Market Intelligence & Agronomy</span>
          <h2 style={{ fontSize: '1.45rem', margin: '0.5rem 0' }}>Regional Price Heatmap & AI Crop Scanner</h2>
          <p style={{ color: '#4A554E', fontSize: '0.9rem', lineHeight: 1.5 }}>
            Compare real-time wholesale prices across Kenyan counties to find the highest-paying market, or snap a leaf photo for instant crop disease diagnosis.
          </p>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
          <img src="/images/farmer.jpg" alt="Farmer Scouting Crop" style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 8 }} />
          <img src="/images/agriculturalproducts.jpg" alt="Harvest Grading" style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 8 }} />
        </div>
      </div>

      {/* Regional Market Price Heatmap */}
      <div className="sand-card">
        <h3 style={{ marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: 8 }}>
          <TrendingUp size={20} color="#1F5136" /> County-by-County Commodity Price Index
        </h3>
        {benchmarks.length === 0 ? (
          <p style={{ color: '#4A554E' }}>No price benchmarks recorded yet.</p>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '0.85rem' }}>
            {benchmarks.map((b) => (
              <div key={b.id} className="slate-ops-card" style={{ padding: '0.95rem' }}>
                <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 700 }}>{b.county_name} County</div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700, margin: '0.2rem 0' }}>{b.commodity_name}</div>
                <div className="tabular-nums" style={{ fontSize: '1.3rem', fontWeight: 800, color: '#1F5136' }}>
                  KES {Number(b.average_price_per_unit).toLocaleString()} / {b.unit}
                </div>
                <small style={{ color: '#4A554E' }}>Updated: {b.effective_date}</small>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* AI Crop Disease & Pest Scanner */}
      <div className="civic-card" style={{ display: 'grid', gap: '1rem' }}>
        <div className="civic-header" style={{ marginBottom: 0 }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <ScanLine size={20} /> AI Crop Disease & Pest Leaf Scanner
          </h3>
        </div>

        {scanFeedback && <div className="pill pill-forest" style={{ padding: '0.65rem', borderRadius: 8 }}>{scanFeedback}</div>}

        <form onSubmit={handleLeafScan} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.85rem', alignItems: 'end' }}>
          <div>
            <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Crop Name *</label>
            <input className="input-field" required value={cropName} onChange={(e) => setCropName(e.target.value)} />
          </div>
          <div>
            <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Upload Diseased Leaf Photo *</label>
            <input type="file" accept="image/*" required className="input-field" onChange={(e) => setLeafFile(e.target.files[0])} />
          </div>
          <button type="submit" className="btn-forest">
            <Upload size={16} /> Scan Crop Leaf
          </button>
        </form>

        {scans.map((s) => (
          <div key={s.id} className="sand-card" style={{ display: 'grid', gridTemplateColumns: '110px 1fr', gap: '1rem', alignItems: 'center' }}>
            <img
              src={s.leaf_image.startsWith('http') ? s.leaf_image : `http://127.0.0.1:8000${s.leaf_image}`}
              alt={s.crop_name}
              style={{ width: 105, height: 105, objectFit: 'cover', borderRadius: 8 }}
            />
            <div>
              <span className="pill pill-terracotta">{s.severity} • {s.confidence_score}% Confidence</span>
              <h4 style={{ margin: '0.35rem 0' }}>{s.crop_name}: {s.detected_condition}</h4>
              <p style={{ fontSize: '0.86rem', color: '#4A554E' }}>{s.diagnosis_summary}</p>
              <div style={{ fontSize: '0.84rem', marginTop: 6 }}>
                <strong>Organic Remedy:</strong> {s.organic_treatment}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Agronomy Guides */}
      {posts.length > 0 && (
        <div className="sand-card" style={{ display: 'grid', gap: '0.85rem' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BookOpen size={20} color="#1F5136" /> Seasonal Agronomy Guides
          </h3>
          {posts.map((p) => (
            <div key={p.id} className="slate-ops-card">
              <span className="pill pill-navy">{p.language}</span>
              <h4 style={{ margin: '0.4rem 0' }}>{p.title}</h4>
              <p style={{ fontSize: '0.9rem', color: '#4A554E' }}>{p.content}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
