import React, { useEffect, useState } from 'react'
import { Menu, X, BarChart3, TrendingUp, AlertTriangle, Lightbulb, Settings } from 'lucide-react'
import { Overview } from './pages/Overview'
import { Heatmap } from './pages/Heatmap'
import { WasteRank } from './pages/WasteRank'
import { Suggestions } from './pages/Suggestions'
import { Budget } from './pages/Budget'
import { wsService } from './services/websocket'
import './App.css'

type Page = 'overview' | 'heatmap' | 'waste' | 'suggestions' | 'budget'

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<Page>('overview')
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [wsConnected, setWsConnected] = useState(false)

  useEffect(() => {
    // 尝试连接 WebSocket
    wsService.connect().then(() => {
      setWsConnected(true)
      console.log('[App] WebSocket 连接成功')
    }).catch(() => {
      console.log('[App] WebSocket 连接失败，使用轮询模式')
    })

    return () => {
      wsService.disconnect()
    }
  }, [])

  const navItems: Array<{ id: Page; label: string; icon: React.ReactNode; description: string }> = [
    {
      id: 'overview',
      label: '成本总览',
      icon: <BarChart3 className="w-5 h-5" />,
      description: '实时成本监控和趋势分析',
    },
    {
      id: 'heatmap',
      label: 'Token 热力图',
      icon: <TrendingUp className="w-5 h-5" />,
      description: '可视化 Token 使用分布',
    },
    {
      id: 'waste',
      label: '浪费排行',
      icon: <AlertTriangle className="w-5 h-5" />,
      description: '检测和排序浪费模式',
    },
    {
      id: 'suggestions',
      label: '优化建议',
      icon: <Lightbulb className="w-5 h-5" />,
      description: 'AI 生成的优化建议',
    },
    {
      id: 'budget',
      label: '预算配置',
      icon: <Settings className="w-5 h-5" />,
      description: '管理成本预算和告警',
    },
  ]

  const renderPage = () => {
    switch (currentPage) {
      case 'overview':
        return <Overview />
      case 'heatmap':
        return <Heatmap />
      case 'waste':
        return <WasteRank />
      case 'suggestions':
        return <Suggestions />
      case 'budget':
        return <Budget />
      default:
        return <Overview />
    }
  }

  const currentNav = navItems.find((item) => item.id === currentPage)

  return (
    <div className="flex h-screen bg-neutral-50">
      {/* 侧边栏 */}
      <aside
        className={`bg-neutral-900 text-white transition-all duration-300 ${
          sidebarOpen ? 'w-64' : 'w-20'
        } flex flex-col border-r border-neutral-800`}
      >
        {/* Logo */}
        <div className="p-4 flex items-center justify-between">
          <div className={`flex items-center gap-2 ${sidebarOpen ? '' : 'justify-center w-full'}`}>
            <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-lg">TS</span>
            </div>
            {sidebarOpen && <span className="font-bold text-lg">TokenScope</span>}
          </div>
        </div>

        {/* 导航菜单 */}
        <nav className="flex-1 space-y-2 px-3 py-4">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setCurrentPage(item.id)
                if (window.innerWidth < 1024) setSidebarOpen(false)
              }}
              className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg transition-all ${
                currentPage === item.id
                  ? 'bg-primary text-white'
                  : 'text-neutral-400 hover:text-white hover:bg-neutral-800'
              }`}
              title={sidebarOpen ? '' : item.label}
            >
              {item.icon}
              {sidebarOpen && (
                <div className="text-left">
                  <p className="text-sm font-medium">{item.label}</p>
                  <p className="text-xs opacity-75">{item.description}</p>
                </div>
              )}
            </button>
          ))}
        </nav>

        {/* 底部信息 */}
        <div className={`p-4 border-t border-neutral-800 ${!sidebarOpen && 'text-center'}`}>
          <div className={`flex items-center gap-2 ${!sidebarOpen && 'justify-center'}`}>
            <div className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-success' : 'bg-warning'}`} />
            {sidebarOpen && (
              <span className="text-xs text-neutral-400">
                {wsConnected ? '实时连接中' : '离线模式'}
              </span>
            )}
          </div>
        </div>

        {/* 收起按钮 */}
        <button
          onClick={() => setSidebarOpen(!sidebarOpen)}
          className="absolute top-4 right-[-16px] bg-neutral-900 border border-neutral-800 rounded-full p-2 text-neutral-400 hover:text-white"
        >
          {sidebarOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
        </button>
      </aside>

      {/* 主内容区 */}
      <main className="flex-1 overflow-auto">
        {/* 顶部栏 */}
        <div className="sticky top-0 bg-white border-b border-neutral-200 px-6 py-4 shadow-sm zIndex-10">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-neutral-900">{currentNav?.label}</h1>
              <p className="text-neutral-600 text-sm mt-1">{currentNav?.description}</p>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-right">
                <p className="text-sm font-medium text-neutral-900">
                  {new Date().toLocaleDateString('zh-CN', {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </p>
                <p className="text-xs text-neutral-600">
                  {new Date().toLocaleTimeString('zh-CN', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* 页面内容 */}
        <div className="p-6 max-w-7xl mx-auto">{renderPage()}</div>
      </main>
    </div>
  )
}

export default App
