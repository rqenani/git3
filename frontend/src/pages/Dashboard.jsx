import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Sidebar from '../components/Sidebar'
import TaskCard from '../components/TaskCard'
import NewTaskModal from '../components/NewTaskModal'
import TaskDetail from './TaskDetail'
export default function Dashboard({ me }) {
  const [filter, setFilter] = useState(null)
  const [q, setQ] = useState('')
  const [tasks, setTasks] = useState([])
  const [openNew, setOpenNew] = useState(false)
  const [selected, setSelected] = useState(null)
  const [notifs, setNotifs] = useState([])
  const [phone, setPhone] = useState('')
  const [flash, setFlash] = useState('')
  const load = () => { api.tasks.list({ status: filter || undefined, q: q || undefined }).then(setTasks); api.notifications.list().then(setNotifs) }
  useEffect(() => { load() }, [filter, q])
  const statusCols = useMemo(() => ({
    open: tasks.filter(t => t.status === 'open'),
    in_progress: tasks.filter(t => t.status === 'in_progress'),
    blocked: tasks.filter(t => t.status === 'blocked'),
    done: tasks.filter(t => t.status === 'done'),
  }), [tasks])
  const sendEmailVerification = async () => {
    try { const res = await fetch('/auth/send-email-verification', { method: 'POST', credentials: 'include' }); const data = await res.json(); setFlash(data.sent ? 'Email verifikimi u dërgua.' : (data.verify_url || 'OK')) } catch { setFlash('Gabim.') }
  }
  const sendPhoneOtp = async () => {
    try { const res = await fetch('/auth/send-phone-otp', { method: 'POST', credentials: 'include', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ phone }) }); const data = await res.json(); setFlash(data.sent ? 'OTP u dërgua me SMS.' : `DEV OTP: ${data.dev_code}`) } catch { setFlash('Gabim.') }
  }
  const verifyPhoneOtp = async () => {
    const code = prompt('Shkruaj kodin 6-shifror:'); if (!code) return
    try { const res = await fetch('/auth/verify-phone-otp', { method: 'POST', credentials: 'include', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ code }) }); const data = await res.json(); setFlash(data.ok ? 'Numri u verifikua.' : 'Kodi i pasaktë.') } catch { setFlash('Gabim.') }
  }
  return (
    <div className="min-h-screen grid grid-rows-[auto_1fr]">
      <Navbar me={me} onSearch={setQ} />
      <div className="grid grid-cols-[14rem_1fr]">
        <Sidebar filter={filter} setFilter={setFilter} />
        <div className="p-4">
          <div className="flex items-center justify-between"><div className="text-xl font-semibold">Puna ime</div><div className="flex items-center gap-2"><button className="btn btn-primary" onClick={()=>setOpenNew(true)}>+ Detyrë</button><div className="relative"><button className="btn">🔔</button>{notifs.length > 0 && <span className="absolute -top-1 -right-1 bg-red-500 w-4 h-4 rounded-full text-xs grid place-items-center">{notifs.filter(n=>!n.read).length}</span>}</div></div></div>
          {/* Verification helpers */}
          <div className="mt-3 grid md:grid-cols-3 gap-3">
            <div className="card"><div className="font-medium mb-2">Verifikim Email</div><button className="btn btn-primary" onClick={sendEmailVerification}>Dërgo link verifikimi</button>{!me.email_verified_at && <div className="text-xs text-amber-300 mt-2">Email i paverifikuar</div>}</div>
            <div className="card"><div className="font-medium mb-2">Verifikim Telefoni</div><input className="w-full bg-slate-800 rounded-xl px-3 py-2 mb-2" placeholder="+355..." value={phone} onChange={e=>setPhone(e.target.value)} /><div className="flex gap-2"><button className="btn btn-primary" onClick={sendPhoneOtp}>Dërgo OTP</button><button className="btn" onClick={verifyPhoneOtp}>Verifiko</button></div></div>
            <div className="card"><div className="font-medium mb-2">Status</div><div className="text-sm text-slate-400">{flash || '—'}</div></div>
          </div>
          {/* Kanban-like columns */}
          <div className="grid md:grid-cols-4 gap-4 mt-4">
            {['open','in_progress','blocked','done'].map(col => (
              <div key={col} className="card">
                <div className="font-medium capitalize mb-3">{col.replace('_',' ')}</div>
                <div className="space-y-3">
                  {statusCols[col].map(t => <TaskCard key={t.id} task={t} onClick={()=>setSelected(t.id)} />)}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
      <NewTaskModal open={openNew} onClose={()=>setOpenNew(false)} onCreated={(t)=>{ setOpenNew(false); setTasks([...tasks, t]) }} />
      {selected && <TaskDetail taskId={selected} onClose={()=>{ setSelected(null); load(); }} />}
    </div>
  )
}
