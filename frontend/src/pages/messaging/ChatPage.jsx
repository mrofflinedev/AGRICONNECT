import { useState, useEffect } from 'react';
import { Send, Image as ImageIcon, MessageSquare } from 'lucide-react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { BlueTick } from '../../components/Navbar';

export default function ChatPage() {
  const { user } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [selectedConv, setSelectedConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState('');
  const [photo, setPhoto] = useState(null);

  const loadConversations = async () => {
    try {
      const res = await axiosClient.get('/messaging/conversations/');
      setConversations(res.data);
      if (res.data.length > 0 && !selectedConv) {
        setSelectedConv(res.data[0]);
      }
    } catch {
      // Ignore if offline
    }
  };

  const loadMessages = async (convId) => {
    try {
      const res = await axiosClient.get(`/messaging/conversations/${convId}/messages/`);
      setMessages(res.data);
    } catch {
      // Ignore if offline
    }
  };

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    if (selectedConv) {
      loadMessages(selectedConv.id);
    }
  }, [selectedConv]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!selectedConv || (!text.trim() && !photo)) return;

    const fd = new FormData();
    fd.append('message_type', photo ? 'IMAGE' : 'TEXT');
    if (text.trim()) fd.append('content', text);
    if (photo) fd.append('attachment', photo);
    fd.append('client_message_id', crypto.randomUUID());

    await axiosClient.post(`/messaging/conversations/${selectedConv.id}/messages/`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    setText('');
    setPhoto(null);
    loadMessages(selectedConv.id);
    loadConversations();
  };

  return (
    <div className="sand-card" style={{ display: 'grid', gridTemplateColumns: 'minmax(240px, 310px) 1fr', gap: '1.25rem', minHeight: 480 }}>
      {/* Left Sidebar: Active Threads */}
      <div style={{ borderRight: '1px solid #D5D0C5', paddingRight: '1rem' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: '0.85rem' }}>
          <MessageSquare size={18} color="#1F5136" /> Direct Negotiations
        </h3>
        {conversations.length === 0 ? (
          <p style={{ fontSize: '0.88rem', color: '#4A554E' }}>
            No chats yet. Click the chat icon on any Marketplace listing to negotiate directly with a farmer or buyer.
          </p>
        ) : (
          <div style={{ display: 'grid', gap: '0.5rem' }}>
            {conversations.map((c) => {
              const otherName = String(c.participant_one) === String(user?.id)
                ? c.participant_two_name
                : c.participant_one_name;
              const isSelected = selectedConv?.id === c.id;

              return (
                <button
                  key={c.id}
                  onClick={() => setSelectedConv(c)}
                  style={{
                    textAlign: 'left',
                    padding: '0.75rem',
                    borderRadius: 8,
                    border: isSelected ? '2px solid #1F5136' : '1px solid #D5D0C5',
                    background: isSelected ? '#E6ECE8' : '#FCFBF7',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ fontWeight: 700, color: '#1C241E' }}>{otherName}</div>
                  {c.listing_title && (
                    <div style={{ fontSize: '0.78rem', color: '#1F5136', fontWeight: 600 }}>
                      Re: {c.listing_title}
                    </div>
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Right Pane: Message Stream */}
      <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
        {!selectedConv ? (
          <div style={{ margin: 'auto', color: '#4A554E' }}>Select a conversation to start messaging.</div>
        ) : (
          <>
            <div style={{ overflowY: 'auto', maxHeight: 380, display: 'grid', gap: '0.65rem', paddingRight: 6 }}>
              {messages.map((m) => {
                const isMine = String(m.sender) === String(user?.id);
                return (
                  <div
                    key={m.id}
                    style={{
                      justifySelf: isMine ? 'end' : 'start',
                      maxWidth: '75%',
                      background: isMine ? '#1F5136' : '#EFECE4',
                      color: isMine ? '#F7F5EF' : '#1C241E',
                      padding: '0.65rem 0.9rem',
                      borderRadius: 10,
                      border: isMine ? 'none' : '1px solid #D5D0C5',
                    }}
                  >
                    <div style={{ fontSize: '0.75rem', opacity: 0.85, marginBottom: 3, fontWeight: 600 }}>
                      {m.sender_name}
                      <BlueTick verified={m.sender_blue_tick} size={13} />
                    </div>
                    {m.content && <div style={{ fontSize: '0.92rem' }}>{m.content}</div>}
                    {m.attachment && (
                      <img
                        src={m.attachment.startsWith('http') ? m.attachment : `http://127.0.0.1:8000${m.attachment}`}
                        alt="Crop Proof"
                        style={{ maxWidth: 210, borderRadius: 6, marginTop: 6 }}
                      />
                    )}
                  </div>
                );
              })}
            </div>

            <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem' }}>
              <label className="btn-sage" style={{ padding: '0.55rem 0.75rem', cursor: 'pointer' }} title="Attach Crop Photo">
                <ImageIcon size={17} />
                <input type="file" accept="image/*" hidden onChange={(e) => setPhoto(e.target.files[0])} />
              </label>
              <input
                className="input-field"
                placeholder={photo ? `Photo selected: ${photo.name}` : 'Type message or negotiate bulk terms...'}
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
              <button type="submit" className="btn-forest">
                <Send size={16} /> Send
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
