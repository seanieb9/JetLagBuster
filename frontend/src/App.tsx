import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import CreateTrip from './pages/CreateTrip'
import Timeline from './pages/Timeline'

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/create" element={<CreateTrip />} />
        <Route path="/trip/:tripId" element={<Timeline />} />
      </Routes>
    </Layout>
  )
}

export default App
