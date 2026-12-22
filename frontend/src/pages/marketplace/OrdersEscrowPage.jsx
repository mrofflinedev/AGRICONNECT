import { useState, useEffect } from 'react';
import { Lock, Smartphone, KeyRound, Users, RefreshCw, AlertCircle } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { getQueuedActions, flushOfflineQueue } from '../../offline/offlineQueue';

export default function OrdersEscrowPage() {
  const { user, isOnline } = useAuth();
  const [orders, setOrders] = useState([]);
  const [escrows, setEscrows] = useState({});
  const [groupBuys, setGroupBuys] = useState([]);
  const [offlineQueue, setOfflineQueue] = useState([]);
  const [otpInputs, setOtpInputs] = useState({});
  const [statusMsg, setStatusMsg] = useState('');

  const loadData = async () => {
    const queued = await getQueuedActions();
    setOfflineQueue(queued);

    try {
      const [ordRes, gbRes] = await Promise.all([
        axiosClient.get('/orders/'),
        axiosClient.get('/orders/group-buys/'),
      ]);
      setOrders(ordRes.data);
      setGroupBuys(gbRes.data);
      localStorage.setItem('cached_orders', JSON.stringify(ordRes.data));

      // Fetch & cache escrow + 4-digit OTP for each order so it works offline at drop-off
      const escrowMap = {};
      for (const ord of ordRes.data) {
        try {
          const escRes = await axiosClient.get(`/payments/escrow/${ord.id}/`);
          escrowMap[ord.id] = escRes.data;
        } catch {
          // Ignore if no escrow record yet
        }
      }
      setEscrows(escrowMap);
      localStorage.setItem('cached_escrows', JSON.stringify(escrowMap));
    } catch {
      const cachedOrd = localStorage.getItem('cached_orders');
      const cachedEsc = localStorage.getItem('cached_escrows');
      if (cachedOrd) setOrders(JSON.parse(cachedOrd));
      if (cachedEsc) setEscrows(JSON.parse(cachedEsc));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleManualSync = async () => {
    const synced = await flushOfflineQueue(axiosClient);
    setStatusMsg(synced > 0 ? `Synced ${synced} offline order(s)!` : 'No pending offline items to sync.');
    loadData();
  };

  const handleStkPush = async (order) => {
    try {
      const res = await axiosClient.post('/payments/stk-push/', {
        order_id: order.id,
        phone_number: user.phone_number,
      });
      setStatusMsg(`${res.data.message} (Ref: ${res.data.transaction.transaction_id})`);
      loadData();
    } catch {
      setStatusMsg('Failed to trigger M-Pesa STK Push.');
    }
  };

  const handleVerifyOtp = async (orderId) => {
    const otp = otpInputs[orderId];
    if (!otp) return;
    try {
      const res = await axiosClient.post(`/payments/escrow/${orderId}/verify-otp/`, { otp });
      setStatusMsg(res.data.message);
      loadData();
    } catch (err) {
      setStatusMsg(err.response?.data?.detail || 'Invalid 4-digit OTP.');
    }
  };

  const handleJoinGroupBuy = async (poolId) => {
    const qty = parseInt(window.prompt('How many units would you like to add to this bulk pool?', '5'), 10);
    if (!qty || qty < 1) return;
    try {
      await axiosClient.post(`/orders/group-buys/${poolId}/join/`, { quantity: qty });
      setStatusMsg('Joined bulk group-buy pool!');
      loadData();
    } catch {
      setStatusMsg('Could not join group-buy pool.');
    }
  };

  return (
    <div style={{ display: 'grid', gap: '1.5rem' }}>
      {/* Visual Header Banner Using buying.jpg & goods.jpg */}
      <div className="sand-card" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1.25rem', alignItems: 'center' }}>
        <div>
          <span className="pill pill-forest"><Lock size={14} /> M-Pesa Escrow & 4-Digit OTP Protection</span>
          <h2 style={{ fontSize: '1.45rem', margin: '0.5rem 0' }}>Orders, Escrow Wallet & Group-Buying</h2>
          <p style={{ color: '#4A554E', fontSize: '0.9rem', lineHeight: 1.5 }}>
            Buyer payments stay safely held in escrow until drop-off inspection. Your 4-digit OTP is cached locally so you can verify delivery even in low-signal rural markets.
          </p>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
          <img src="/images/buying.jpg" alt="Bulk Buying" style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 8, border: '1px solid #D5D0C5' }} />
          <img src="/images/goods.jpg" alt="Produce Dispatch" style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 8, border: '1px solid #D5D0C5' }} />
        </div>
      </div>

      {statusMsg && <div className="pill pill-forest" style={{ padding: '0.75rem 1rem', borderRadius: 8 }}>{statusMsg}</div>}
           {/* Offline Sync Queue Monitor */}
      {offlineQueue.length > 0 && (
        <div className="slate-ops-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <span className="pill pill-amber"><AlertCircle size={14} /> {offlineQueue.length} Offline Order(s) Queued</span>
            <p style={{ fontSize: '0.86rem', color: '#4A554E', marginTop: 4 }}>
              Saved safely in your device storage. Will sync automatically when network returns.
            </p>
          </div>
          {isOnline && (
            <button className="btn-forest" onClick={handleManualSync}>
              <RefreshCw size={15} /> Sync Now
            </button>
          )}
        </div>
      )}

      {/* Active Orders & M-Pesa Escrow Split Cards */}
      <div className="sand-card" style={{ display: 'grid', gap: '1rem' }}>
        <h3>Your Orders & Escrow Status</h3>
        {orders.length === 0 ? (
          <p style={{ color: '#4A554E' }}>No orders placed yet. Browse the Marketplace to order produce or inputs.</p>
        ) : (
          orders.map((ord) => {
            const esc = escrows[ord.id];
            const isBuyer = user && String(ord.buyer) === String(user.id);

            return (
              <div key={ord.id} className="slate-ops-card" style={{ display: 'grid', gap: '0.75rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                  <div>
                    <strong className="tabular-nums">{ord.order_number}</strong> — {ord.product_title} ({ord.quantity} units)
                    <div style={{ fontSize: '0.84rem', color: '#4A554E' }}>
                      Buyer: {ord.buyer_name} • Farmer: {ord.farmer_name}
                    </div>
                  </div>
                  <span className="pill pill-navy">{ord.status}</span>
                </div>

                {/* Transparent 3-Way Escrow Breakdown */}
                <div className="tabular-nums" style={{ display: 'flex', gap: '1.25rem', flexWrap: 'wrap', fontSize: '0.88rem', background: '#F7F5EF', padding: '0.65rem 0.85rem', borderRadius: 8, border: '1px solid #D5D0C5' }}>
                  <div>Total: <strong>KES {Number(ord.total_price).toLocaleString()}</strong></div>
                  {esc && (
                    <>
                      <div>Farmer Net: <strong>KES {Number(esc.net_farmer_payout).toLocaleString()}</strong></div>
                      <div>Transport: <strong>KES {Number(esc.transporter_payout).toLocaleString()}</strong></div>
                      <div>Escrow: <strong>{esc.status}</strong></div>
                    </>
                  )}
                </div>

                {/* Buyer M-Pesa STK Push Action */}
                {isBuyer && ord.status === 'PENDING_PAYMENT' && (
                  <button className="btn-forest" style={{ width: 'fit-content' }} onClick={() => handleStkPush(ord)}>
                    <Smartphone size={16} /> Pay KES {Number(ord.total_price).toLocaleString()} via M-Pesa STK Push
                  </button>
                )}

                {/* Buyer Offline-Cached 4-Digit Delivery OTP */}
                {isBuyer && esc && esc.status === 'HELD' && (
                  <div style={{ background: '#DCE8E0', padding: '0.7rem 0.9rem', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.88rem', fontWeight: 600 }}>
                      <KeyRound size={15} style={{ verticalAlign: 'middle', marginRight: 5 }} />
                      Your 4-Digit Delivery Release OTP (Share only after inspecting goods):
                    </span>
                    <strong className="tabular-nums" style={{ fontSize: '1.25rem', letterSpacing: '3px', color: '#163B27' }}>
                      {esc.delivery_otp}
                    </strong>
                  </div>
                )}

                {/* Farmer / Transporter OTP Verification Input */}
                {!isBuyer && esc && esc.status === 'HELD' && (
                  <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                    <input
                      className="input-field tabular-nums"
                      style={{ maxWidth: 180 }}
                      maxLength={4}
                      placeholder="Enter Buyer 4-digit OTP"
                      value={otpInputs[ord.id] || ''}
                      onChange={(e) => setOtpInputs({ ...otpInputs, [ord.id]: e.target.value })}
                    />
                    <button className="btn-forest" onClick={() => handleVerifyOtp(ord.id)}>
                      Verify OTP & Release Split Payout
                    </button>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Customer Bulk Group-Buying Pools */}
      <div className="civic-card" style={{ display: 'grid', gap: '0.9rem' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Users size={20} /> Active Bulk Group-Buy Pools (Pool Orders to Unlock Wholesale Prices)
        </h3>
        {groupBuys.length === 0 ? (
          <p style={{ color: '#4A554E', fontSize: '0.9rem' }}>No open group-buy pools right now.</p>
        ) : (
          groupBuys.map((gb) => (
            <div key={gb.id} className="sand-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
              <div>
                <strong>{gb.product_title}</strong>
                <div className="tabular-nums" style={{ fontSize: '0.88rem', color: '#4A554E' }}>
                  Progress: <strong>{gb.current_quantity} / {gb.target_quantity}</strong> units pooled
                </div>
              </div>
              <button className="btn-sage" onClick={() => handleJoinGroupBuy(gb.id)}>
                Join Pool
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
