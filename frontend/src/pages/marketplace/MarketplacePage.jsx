import { useState, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { MapPin, PlusCircle, QrCode, ShoppingBag, MessageSquare, Heart, WifiOff } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { enqueueOfflineAction } from '../../offline/offlineQueue';
import { BlueTick } from '../../components/Navbar';
import { FALLBACK_COUNTIES, FALLBACK_SUBCOUNTIES_BY_COUNTY } from '../../data/kenyaLocations';

export default function MarketplacePage() {
  const { user, isOnline } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [listings, setListings] = useState([]);
  const [counties, setCounties] = useState(FALLBACK_COUNTIES);
  const [subCounties, setSubCounties] = useState([]);
  const [wards, setWards] = useState([]);
  const [markets, setMarkets] = useState([]);
  const [formSubCounties, setFormSubCounties] = useState([]);
  const [formWards, setFormWards] = useState([]);
  const [categories, setCategories] = useState([]);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [activeQR, setActiveQR] = useState(null);
  const [statusBanner, setStatusBanner] = useState('');

  const [filters, setFilters] = useState({
    county: searchParams.get('county') || '', sub_county: '', ward: '', market: '',
    listing_type: searchParams.get('listing_type') || '', quality_grade: '', search: '',
  });

  const [newListing, setNewListing] = useState({
    category: '', listing_type: 'PRODUCE', title: '', description: '',
    price_per_unit: '', unit: 'kg', available_units: '50', minimum_order_quantity: '1',
    quality_grade: 'GRADE_1', is_organic: false, harvest_status: 'HARVESTED',
    inputs_used: '', county: '', sub_county: '', ward: '',
  });
  const [listingPhotos, setListingPhotos] = useState([]);

  useEffect(() => {
    axiosClient.get('/locations/counties/').then((res) => {
      if (Array.isArray(res.data?.results || res.data) && res.data.length > 0) setCounties(res.data?.results || res.data);
    }).catch(() => {});
    axiosClient.get('/marketplace/categories/').then((res) => setCategories(res.data)).catch(() => {});
  }, []);

  const handleFilterCountyChange = (countyId) => {
    setFilters({ ...filters, county: countyId, sub_county: '', ward: '', market: '' });
    setWards([]); setMarkets([]);
    if (!countyId) return setSubCounties([]);
    const matched = counties.find((c) => String(c.id) === String(countyId));
    setSubCounties(matched ? (FALLBACK_SUBCOUNTIES_BY_COUNTY[matched.name] || []) : []);
    axiosClient.get(`/locations/sub-counties/?county=${countyId}`).then((res) => {
      if (Array.isArray(res.data?.results || res.data) && res.data.length > 0) setSubCounties(res.data?.results || res.data);
    }).catch(() => {});
  };

  const handleFilterSubCountyChange = (subCountyId) => {
    setFilters({ ...filters, sub_county: subCountyId, ward: '', market: '' });
    setMarkets([]);
    if (!subCountyId) return setWards([]);
    const matchedSub = subCounties.find((sc) => String(sc.id) === String(subCountyId));
    if (matchedSub?.wards) {
      setWards(matchedSub.wards.map((wName, idx) => ({ id: `${subCountyId}-${idx}`, name: wName })));
    }
    axiosClient.get(`/locations/wards/?sub_county=${subCountyId}`).then((res) => {
      if (Array.isArray(res.data?.results || res.data) && res.data.length > 0) setWards(res.data?.results || res.data);
    }).catch(() => {});
    axiosClient.get(`/locations/markets/?sub_county=${subCountyId}`).then((res) => setMarkets(res.data?.results || res.data || [])).catch(() => {});
  };

  const handleFilterWardChange = (wardValue) => {
    setFilters({ ...filters, ward: wardValue, market: '' });
    if (wardValue && !String(wardValue).includes('-')) {
      axiosClient.get(`/locations/markets/?ward=${wardValue}`).then((res) => {
        if (Array.isArray(res.data?.results || res.data) && res.data.length > 0) setMarkets(res.data);
      }).catch(() => {});
    }
  };
  const fetchListings = async () => {
    try {
      const params = new URLSearchParams();
      if (filters.county) params.set('county', filters.county);
      if (filters.sub_county) params.set('sub_county', filters.sub_county);
      if (filters.listing_type) params.set('listing_type', filters.listing_type);
      if (filters.quality_grade) params.set('quality_grade', filters.quality_grade);
      const selectedWardObj = wards.find((w) => String(w.id) === String(filters.ward));
      const combinedSearch = [filters.search, selectedWardObj ? selectedWardObj.name : '', filters.market].filter(Boolean).join(' ');
      if (combinedSearch) params.set('search', combinedSearch);
      const res = await axiosClient.get(`/marketplace/listings/?${params.toString()}`);
      setListings(res.data);
      localStorage.setItem('cached_listings', JSON.stringify(res.data));
    } catch {
      const cached = localStorage.getItem('cached_listings');
      if (cached) setListings(JSON.parse(cached));
    }
  };

  useEffect(() => { fetchListings(); }, [filters]);

  const handleNewListingCounty = (countyId) => {
    setNewListing({ ...newListing, county: countyId, sub_county: '', ward: '' });
    setFormWards([]);
    if (!countyId) return setFormSubCounties([]);
    const matched = counties.find((c) => String(c.id) === String(countyId));
    setFormSubCounties(matched ? (FALLBACK_SUBCOUNTIES_BY_COUNTY[matched.name] || []) : []);
    axiosClient.get(`/locations/sub-counties/?county=${countyId}`).then((res) => {
      if (Array.isArray(res.data?.results || res.data) && res.data.length > 0) setFormSubCounties(res.data);
    }).catch(() => {});
  };

  const handleNewListingSubCounty = (subCountyId) => {
    setNewListing({ ...newListing, sub_county: subCountyId, ward: '' });
    if (!subCountyId) return setFormWards([]);
    axiosClient.get(`/locations/wards/?sub_county=${subCountyId}`).then((res) => setFormWards(res.data || [])).catch(() => {});
  };

  const handleCreateListing = async (e) => {
    e.preventDefault();
    try {
      const fd = new FormData();
      Object.entries(newListing).forEach(([k, v]) => { if (v !== '' && v !== null) fd.append(k, v); });
      for (const file of listingPhotos) fd.append('uploaded_images', file);
      await axiosClient.post('/marketplace/listings/', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      setShowCreateForm(false);
      setStatusBanner('Listing published with auto-generated Traceability QR Code!');
      fetchListings();
    } catch {
      setStatusBanner('Failed to create listing. Ensure all required fields are filled.');
    }
  };

  const handleQuickOrder = async (item) => {
    if (!user) return navigate('/login');
    const qtyStr = window.prompt(`Enter quantity (${item.unit}, min ${item.minimum_order_quantity}):`, String(item.minimum_order_quantity));
    const quantity = parseInt(qtyStr, 10);
    if (!quantity || quantity < item.minimum_order_quantity) return;
    const payload = {
      product: item.id, quantity, agreed_unit_price: item.price_per_unit,
      delivery_fee: '300.00', delivery_county: user.county || item.county, delivery_sub_county: user.sub_county || item.sub_county,
    };
    if (!isOnline) {
      await enqueueOfflineAction('/orders/', payload);
      return setStatusBanner('Offline Mode: Order queued and will auto-sync when online!');
    }
    try {
      const res = await axiosClient.post('/orders/', payload);
      setStatusBanner(`Order ${res.data.order_number} created! Go to Orders & Escrow to pay via M-Pesa.`);
    } catch (err) {
      setStatusBanner(err.response?.data?.detail || 'Could not place order.');
    }
  };

  const handleStartChat = async (item) => {
    if (!user) return navigate('/login');
    await axiosClient.post('/messaging/conversations/', { participant_two: item.seller, listing: item.id });
    navigate('/messages');
  };

  const getListingImage = (item) => {
    if (item.images && item.images.length > 0) {
      const img = item.images[0].image;
      return img.startsWith('http') ? img : `http://127.0.0.1:8000${img}`;
    }
    if (item.listing_type === 'EQUIPMENT') return '/images/goods.jpg';
    if (item.listing_type === 'INPUT') return '/images/farmer.jpg';
    return '/images/buying.jpg';
  };
  return (
    <div style={{ display: 'grid', gap: '1.5rem' }}>
      <div className="sand-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '1rem' }}>
          <div>
            <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Agricultural Marketplace & Input Hub</h2>
            <p style={{ color: '#4A554E', fontSize: '0.9rem' }}>
              Narrow down verified produce, flash deals, seeds, and equipment from County → Sub-County → Ward → Local Market.
            </p>
          </div>
          {user && ['FARMER', 'AGROVET'].includes(user.role) && (
            <button className="btn-forest" onClick={() => setShowCreateForm(!showCreateForm)}>
              <PlusCircle size={18} /> {showCreateForm ? 'Close Form' : 'Post Produce / Input'}
            </button>
          )}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '0.75rem', marginBottom: '0.75rem' }}>
          <select className="input-field" value={filters.county} onChange={(e) => handleFilterCountyChange(e.target.value)}>
            <option value="">1. All 47 Counties</option>
            {counties.map((c) => <option key={c.id} value={c.id}>{c.code} - {c.name}</option>)}
          </select>
          <select className="input-field" value={filters.sub_county} disabled={!filters.county} onChange={(e) => handleFilterSubCountyChange(e.target.value)}>
            <option value="">{filters.county ? '2. All Sub-Counties' : '2. Select County First'}</option>
            {subCounties.map((sc) => <option key={sc.id} value={sc.id}>{sc.name}</option>)}
          </select>
          <select className="input-field" value={filters.ward} disabled={!filters.sub_county} onChange={(e) => handleFilterWardChange(e.target.value)}>
            <option value="">{filters.sub_county ? '3. All Wards' : '3. Select Sub-County First'}</option>
            {wards.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <select className="input-field" value={filters.market} disabled={!filters.sub_county} onChange={(e) => setFilters({ ...filters, market: e.target.value })}>
            <option value="">{markets.length > 0 ? '4. All Market Hubs' : '4. Local Market Hub'}</option>
            {markets.map((m) => <option key={m.id} value={m.name}>{m.name} ({m.primary_market_day})</option>)}
          </select>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.75rem' }}>
          <input className="input-field" placeholder="Search tomatoes, maize, tilapia, fertilizer..." value={filters.search} onChange={(e) => setFilters({ ...filters, search: e.target.value })} />
          <select className="input-field" value={filters.listing_type} onChange={(e) => setFilters({ ...filters, listing_type: e.target.value })}>
            <option value="">All Listing Types</option>
            <option value="PRODUCE">Farm Produce</option>
            <option value="SURPLUS_FLASH">Zero-Waste Flash Deals</option>
            <option value="INPUT">Seeds & Fertilizers</option>
            <option value="EQUIPMENT">Equipment Rentals</option>
          </select>
          <select className="input-field" value={filters.quality_grade} onChange={(e) => setFilters({ ...filters, quality_grade: e.target.value })}>
            <option value="">All Quality Grades</option>
            <option value="GRADE_1">Grade 1 (Premium)</option>
            <option value="GRADE_2">Grade 2 (Standard)</option>
            <option value="SECONDS">Seconds / Processing</option>
          </select>
        </div>
      </div>

      {statusBanner && (
        <div className="pill pill-forest" style={{ padding: '0.75rem 1rem', borderRadius: 8 }}>
          {!isOnline && <WifiOff size={15} />} {statusBanner}
        </div>
      )}

      {showCreateForm && (
        <form onSubmit={handleCreateListing} className="civic-card form-grid">
          <div className="civic-header" style={{ marginBottom: 0 }}>
            <h3>Publish New Listing (Auto-Generates Batch Traceability QR Code)</h3>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Listing Type *</label>
              <select className="input-field" value={newListing.listing_type} onChange={(e) => setNewListing({ ...newListing, listing_type: e.target.value })}>
                <option value="PRODUCE">Farm Produce</option>
                <option value="SURPLUS_FLASH">Zero-Waste Surplus Flash Deal</option>
                <option value="INPUT">Agro-Input (Seeds / Fertilizer)</option>
                <option value="EQUIPMENT">Equipment Rental</option>
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Category *</label>
              <select className="input-field" required value={newListing.category} onChange={(e) => setNewListing({ ...newListing, category: e.target.value })}>
                <option value="">Select Category</option>
                {categories.map((cat) => <option key={cat.id} value={cat.id}>{cat.name}</option>)}
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Product Title *</label>
              <input className="input-field" required placeholder="e.g., Grade 1 Roma Tomatoes" value={newListing.title} onChange={(e) => setNewListing({ ...newListing, title: e.target.value })} />
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Price per Unit (KES) *</label>
              <input type="number" className="input-field" required value={newListing.price_per_unit} onChange={(e) => setNewListing({ ...newListing, price_per_unit: e.target.value })} />
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Unit *</label>
              <select className="input-field" value={newListing.unit} onChange={(e) => setNewListing({ ...newListing, unit: e.target.value })}>
                <option value="kg">Kilogram (kg)</option>
                <option value="sack_90kg">90kg Sack</option>
                <option value="crate">Crate</option>
                <option value="bunch">Bunch</option>
                <option value="l">Litre (L)</option>
                <option value="piece">Piece</option>
                <option value="hour">Per Hour (Rental)</option>
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Available Stock *</label>
              <input type="number" className="input-field" required value={newListing.available_units} onChange={(e) => setNewListing({ ...newListing, available_units: e.target.value })} />
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Min Order Qty *</label>
              <input type="number" className="input-field" required value={newListing.minimum_order_quantity} onChange={(e) => setNewListing({ ...newListing, minimum_order_quantity: e.target.value })} />
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.85rem' }}>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>County *</label>
              <select className="input-field" required value={newListing.county} onChange={(e) => handleNewListingCounty(e.target.value)}>
                <option value="">Select County</option>
                {counties.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Sub-County *</label>
              <select className="input-field" required value={newListing.sub_county} onChange={(e) => handleNewListingSubCounty(e.target.value)}>
                <option value="">Select Sub-County</option>
                {formSubCounties.map((sc) => <option key={sc.id} value={sc.id}>{sc.name}</option>)}
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Ward</label>
              <select className="input-field" value={newListing.ward} onChange={(e) => setNewListing({ ...newListing, ward: e.target.value })}>
                <option value="">Select Ward</option>
                {formWards.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>
            </div>
            <div>
              <label style={{ fontWeight: 600, fontSize: '0.85rem' }}>Product Photos</label>
              <input type="file" multiple accept="image/*" className="input-field" onChange={(e) => setListingPhotos(e.target.files)} />
            </div>
          </div>
          <textarea className="input-field" rows={2} placeholder="Describe harvest quality, organic inputs used, or rental terms..." value={newListing.description} onChange={(e) => setNewListing({ ...newListing, description: e.target.value })} />
          <button type="submit" className="btn-forest" style={{ width: 'fit-content' }}>Publish Listing</button>
        </form>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(295px, 1fr))', gap: '1.25rem' }}>
        {listings.map((item) => (
          <div key={item.id} className="sand-card" style={{ padding: 0, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div style={{ position: 'relative' }}>
              <img
                src={getListingImage(item)}
                alt={item.title}
                onError={(e) => { e.currentTarget.src = '/images/buying.jpg'; }}
                style={{ width: '100%', height: 190, objectFit: 'cover' }}
              />
              <span
                className={item.listing_type === 'SURPLUS_FLASH' ? 'pill pill-terracotta' : 'pill pill-forest'}
                style={{ position: 'absolute', top: 10, left: 10 }}
              >
                {item.listing_type.replace('_', ' ')}
              </span>

              {item.traceability_qr && (
                <button
                  onClick={() => setActiveQR(item)}
                  title="Inspect Batch Traceability QR"
                  style={{
                    position: 'absolute',
                    top: 10,
                    right: 10,
                    background: '#F7F5EF',
                    border: '1px solid #1C241E',
                    borderRadius: 6,
                    padding: '0.3rem 0.5rem',
                    cursor: 'pointer',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 4,
                    fontSize: '0.78rem',
                    fontWeight: 700,
                  }}
                >
                  <QrCode size={14} /> QR Passport
                </button>
              )}
            </div>

            <div style={{ padding: '1.15rem', flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <div>
                <div style={{ fontSize: '0.82rem', color: '#4A554E', fontWeight: 600, display: 'flex', alignItems: 'center' }}>
                  {item.seller_name}
                  <BlueTick verified={item.seller_blue_tick} size={15} />
                </div>

                <h3 style={{ fontSize: '1.12rem', margin: '0.3rem 0 0.45rem', color: '#1C241E' }}>{item.title}</h3>

                <div className="tabular-nums" style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1F5136' }}>
                  KES {Number(item.price_per_unit).toLocaleString()}{' '}
                  <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>/ {item.unit}</span>
                </div>

                <div style={{ fontSize: '0.84rem', color: '#4A554E', marginTop: 6 }}>
                  <MapPin size={14} style={{ verticalAlign: 'middle' }} /> {item.sub_county_name}, {item.county_name}
                </div>

                <div className="tabular-nums" style={{ fontSize: '0.82rem', color: '#4A554E', marginTop: 3 }}>
                  Stock: <strong>{item.available_units} {item.unit}</strong> • Min Order: {item.minimum_order_quantity}
                </div>
              </div>

              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem' }}>
                <button className="btn-forest" style={{ flex: 1, padding: '0.55rem 0.8rem', fontSize: '0.86rem' }} onClick={() => handleQuickOrder(item)}>
                  <ShoppingBag size={15} /> Buy Now
                </button>
                <button className="btn-sage" style={{ padding: '0.55rem 0.7rem' }} onClick={() => handleStartChat(item)} title="Chat & Negotiate">
                  <MessageSquare size={15} />
                </button>
                <button
                  className="btn-sage"
                  style={{ padding: '0.55rem 0.7rem' }}
                  onClick={() => axiosClient.post(`/marketplace/listings/${item.id}/save/`).then(() => setStatusBanner('Watchlist updated!'))}
                  title="Save Item"
                >
                  <Heart size={15} />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {activeQR && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(28, 36, 30, 0.78)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100,
          padding: '1rem',
        }}>
          <div className="civic-card" style={{ maxWidth: 400, width: '100%', textAlign: 'center' }}>
            <h3 style={{ marginBottom: '0.5rem' }}>Batch Traceability Passport</h3>
            <p style={{ fontSize: '0.88rem', color: '#4A554E', marginBottom: '0.75rem' }}>{activeQR.title}</p>
            <img
              src={activeQR.traceability_qr.startsWith('http') ? activeQR.traceability_qr : `http://127.0.0.1:8000${activeQR.traceability_qr}`}
              alt="Batch QR"
              style={{ width: 190, height: 190, margin: '0 auto', border: '2px solid #1F5136', borderRadius: 8 }}
            />
            <div style={{ fontSize: '0.84rem', textAlign: 'left', background: '#F7F5EF', padding: '0.75rem', borderRadius: 8, marginTop: '0.9rem' }}>
              <div><strong>Producer:</strong> {activeQR.seller_name}</div>
              <div><strong>Origin:</strong> {activeQR.sub_county_name}, {activeQR.county_name}</div>
              <div><strong>Grade:</strong> {activeQR.quality_grade}</div>
              <div><strong>Inputs Used:</strong> {activeQR.inputs_used || 'Standard Good Agricultural Practices'}</div>
            </div>
            <button className="btn-forest" style={{ marginTop: '1rem', width: '100%' }} onClick={() => setActiveQR(null)}>
              Close Passport
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

