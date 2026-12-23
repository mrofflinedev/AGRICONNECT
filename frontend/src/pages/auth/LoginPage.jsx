import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { LogIn, Eye, EyeOff } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const ADMIN_ROLES = ['SUPER_ADMIN', 'REGIONAL_ADMIN', 'COUNTY_ADMIN', 'SUBCOUNTY_ADMIN'];

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const userData = await login(email, password);
      if (ADMIN_ROLES.includes(userData.role)) {
        navigate('/admin-portal');
      } else if (userData.kyc_status !== 'APPROVED' || !userData.is_profile_completed) {
        navigate('/profile');
      } else {
        navigate('/marketplace');
      }
    } catch {
      setError('Invalid email or password. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 440, margin: '2rem auto' }}>
      <div className="civic-card">
        <div className="civic-header">
          <h2 style={{ fontSize: '1.3rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <LogIn size={20} /> Sign In to AgriConnect
          </h2>
        </div>

        {searchParams.get('registered') && (
          <div className="pill pill-forest" style={{ width: '100%', padding: '0.65rem', borderRadius: 8, marginBottom: '1rem' }}>
            Account created! Sign in below to submit your KYC/KYB documents.
          </div>
        )}

        {error && (
          <div className="pill pill-terracotta" style={{ width: '100%', padding: '0.65rem', borderRadius: 8, marginBottom: '1rem' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="form-grid">
          <div>
            <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Email Address</label>
            <input
              type="email"
              className="input-field"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div>
            <label style={{ fontWeight: 600, fontSize: '0.88rem' }}>Password</label>
            <div style={{ position: 'relative' }}>
              <input
                type={showPassword ? 'text' : 'password'}
                className="input-field"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                style={{ paddingRight: '2.8rem' }}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                style={{
                  position: 'absolute',
                  right: '0.7rem',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  color: '#555',
                  display: 'flex',
                  alignItems: 'center',
                  padding: 0,
                }}
              >
                {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>
          </div>

          <button type="submit" className="btn-forest" disabled={loading}>
            {loading ? 'Signing In...' : 'Sign In'}
          </button>
        </form>

        <p style={{ marginTop: '1rem', fontSize: '0.9rem', textAlign: 'center' }}>
          New to AgriConnect? <Link to="/register" style={{ color: '#1F5136', fontWeight: 700 }}>Register Here</Link>
        </p>
      </div>
    </div>
  );
}