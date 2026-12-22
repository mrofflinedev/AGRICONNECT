import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Home,
  Store,
  ShoppingBag,
  Truck,
  Sprout,
  MessageSquare,
  UserCheck,
  ShieldAlert,
  LogOut,
  WifiOff,
  CheckCircle2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function BlueTick({ verified, size = 16 }) {
  if (!verified) return null;
  return (
    <span title="Verified ID & M-Pesa Account" style={{ display: 'inline-flex', alignItems: 'center', marginLeft: 4 }}>
      <CheckCircle2 size={size} color="#0284C7" fill="#E0F2FE" />
    </span>
  );
}

export default function Navbar() {
  const { user, logout, isOnline } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const isAdmin =
    user &&
    (['SUPER_ADMIN', 'REGIONAL_ADMIN', 'COUNTY_ADMIN', 'ADMIN'].includes(user.role) ||
      user.is_staff ||
      user.is_superuser);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navLinkStyle = (path) => ({
    display: 'inline-flex',
    alignItems: 'center',
    gap: 6,
    padding: '0.5rem 0.85rem',
    borderRadius: 8,
    textDecoration: 'none',
    fontWeight: 700,
    fontSize: '0.92rem',
    background: location.pathname === path ? '#1F5136' : 'transparent',
    color: location.pathname === path ? '#FFFFFF' : '#1C241E',
    border: location.pathname === path ? '1px solid #1F5136' : '1px solid transparent',
  });
  return (
    <header style={{ background: '#F7F5EF', borderBottom: '2px solid #D5D0C5', position: 'sticky', top: 0, zIndex: 50 }}>
      {!isOnline && (
        <div style={{ background: '#B45309', color: '#FFFFFF', textAlign: 'center', padding: '0.35rem', fontSize: '0.85rem', fontWeight: 700 }}>
          <WifiOff size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
          No Internet — Your orders are saved on your phone and will send automatically when network returns.
        </div>
      )}

      <div style={{ maxWidth: 1240, margin: '0 auto', padding: '0.75rem 1rem', display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '0.75rem' }}>
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 8, textDecoration: 'none', color: '#1F5136', fontWeight: 900, fontSize: '1.3rem' }}>
          <Sprout size={26} color="#1F5136" />
          <span>AgriConnect</span>
        </Link>

        <nav style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '0.35rem' }}>
          <Link to="/" style={navLinkStyle('/')}>
            <Home size={17} /> Home
          </Link>

          <Link to="/marketplace" style={navLinkStyle('/marketplace')}>
            <Store size={17} /> Buy & Sell
          </Link>

          {user && (
            <>
              <Link to="/orders" style={navLinkStyle('/orders')}>
                <ShoppingBag size={17} /> My Orders
              </Link>

              <Link to="/logistics" style={navLinkStyle('/logistics')}>
                <Truck size={17} /> Transport
              </Link>

              <Link to="/messages" style={navLinkStyle('/messages')}>
                <MessageSquare size={17} /> Chat
              </Link>
            </>
          )}

          <Link to="/advisory" style={navLinkStyle('/advisory')}>
            <Sprout size={17} /> Prices & Crop Help
          </Link>

          {user && (
            <Link to="/profile" style={navLinkStyle('/profile')}>
              <UserCheck size={17} /> My Account
            </Link>
          )}

          {isAdmin && (
            <Link
              to="/admin-portal"
              style={{
                ...navLinkStyle('/admin-portal'),
                background: location.pathname === '/admin-portal' ? '#1B365D' : '#E0E7FF',
                color: location.pathname === '/admin-portal' ? '#FFFFFF' : '#1B365D',
                border: '1px solid #1B365D',
              }}
            >
              <ShieldAlert size={17} /> Admin Panel
            </Link>
          )}
        </nav>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          {user ? (
            <>
              <span style={{ fontSize: '0.88rem', fontWeight: 700, color: '#1C241E', display: 'inline-flex', alignItems: 'center' }}>
                {user.username}
                <BlueTick verified={user.is_verified_blue_tick} />
              </span>
              <button onClick={handleLogout} className="btn-sage" style={{ padding: '0.45rem 0.75rem', fontSize: '0.85rem' }}>
                <LogOut size={15} /> Exit
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-sage" style={{ textDecoration: 'none', padding: '0.45rem 0.85rem' }}>
                Sign In
              </Link>
              <Link to="/register" className="btn-forest" style={{ textDecoration: 'none', padding: '0.45rem 0.85rem' }}>
                Join Free
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
