import { useEffect, useRef, useState } from 'react'
import type { ComponentType } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import {
  AtlasMarkIcon,
  CalendarIcon,
  FocusIcon,
  InboxIcon,
  LogoutIcon,
  MoreIcon,
  ProjectsIcon,
  ReflectIcon,
  SettingsIcon,
  TasksIcon,
  TodayIcon,
  UserIcon,
} from './Icons'

const primaryItems = [
  { to: '/', label: 'Today', icon: TodayIcon, end: true, enabled: true },
  { to: '/projects', label: 'Projects', icon: ProjectsIcon, enabled: true },
  { to: '/tasks', label: 'Tasks', icon: TasksIcon, enabled: true },
  { to: '/focus', label: 'Focus', icon: FocusIcon, enabled: false },
  { to: '/reflect', label: 'Reflect', icon: ReflectIcon, enabled: false },
]

const secondaryItems = [
  { to: '/inbox', label: 'Inbox', icon: InboxIcon, enabled: true },
  { to: '/calendar', label: 'Calendar', icon: CalendarIcon, enabled: false },
]

interface MoreItem {
  label: string
  icon: ComponentType<{ size?: number }>
  to?: string
  enabled: boolean
}

const moreItems: MoreItem[] = [
  { label: 'Reflect', icon: ReflectIcon, enabled: false },
  { to: '/inbox', label: 'Inbox', icon: InboxIcon, enabled: true },
  { label: 'Calendar', icon: CalendarIcon, enabled: false },
  { label: 'Settings', icon: SettingsIcon, enabled: false },
]

const COMING_SOON = 'Coming in a later milestone'

function navClass({ isActive }: { isActive: boolean }) {
  return isActive ? 'nav__link nav__link--active' : 'nav__link'
}

export function Sidebar() {
  const { account, logout } = useAuth()
  const navigate = useNavigate()
  const [moreOpen, setMoreOpen] = useState(false)
  const moreRef = useRef<HTMLDialogElement>(null)

  async function handleLogout() {
    setMoreOpen(false)
    await logout()
    navigate('/login', { replace: true })
  }

  useEffect(() => {
    const dialog = moreRef.current
    if (!dialog) {
      return
    }

    if (moreOpen && !dialog.open) {
      dialog.showModal()
    } else if (!moreOpen && dialog.open) {
      dialog.close()
    }
  }, [moreOpen])

  return (
    <>
      <aside className="sidebar">
        <Link to="/" className="brand" aria-label="ATLAS home" title="ATLAS">
          <span className="brand__mark">
            <AtlasMarkIcon size={22} />
          </span>
          <span className="brand__word">ATLAS</span>
        </Link>

        <nav className="nav" aria-label="Primary">
          <ul className="nav__list">
            {primaryItems.map((item) => {
              const Icon = item.icon
              return (
                <li key={item.label}>
                  {item.enabled ? (
                    <NavLink
                      to={item.to}
                      end={item.end}
                      className={navClass}
                      aria-label={item.label}
                      title={item.label}
                    >
                      <Icon />
                      <span className="nav__label">{item.label}</span>
                    </NavLink>
                  ) : (
                    <span
                      className="nav__link nav__link--disabled"
                      role="link"
                      aria-disabled="true"
                      aria-label={`${item.label} — ${COMING_SOON}`}
                      title={`${item.label} — ${COMING_SOON}`}
                    >
                      <Icon />
                      <span className="nav__label">{item.label}</span>
                    </span>
                  )}
                </li>
              )
            })}
          </ul>

          <div className="nav__divider" role="separator" />

          <ul className="nav__list">
            {secondaryItems.map((item) => {
              const Icon = item.icon
              return (
                <li key={item.label}>
                  {item.enabled ? (
                    <NavLink
                      to={item.to}
                      className={navClass}
                      aria-label={item.label}
                      title={item.label}
                    >
                      <Icon />
                      <span className="nav__label">{item.label}</span>
                    </NavLink>
                  ) : (
                    <span
                      className="nav__link nav__link--disabled"
                      role="link"
                      aria-disabled="true"
                      aria-label={`${item.label} — ${COMING_SOON}`}
                      title={`${item.label} — ${COMING_SOON}`}
                    >
                      <Icon />
                      <span className="nav__label">{item.label}</span>
                    </span>
                  )}
                </li>
              )
            })}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <span
            className="nav__link nav__link--disabled"
            role="link"
            aria-disabled="true"
            aria-label={`Settings — ${COMING_SOON}`}
            title={`Settings — ${COMING_SOON}`}
          >
            <SettingsIcon />
            <span className="nav__label">Settings</span>
          </span>
          <NavLink
            to="/account"
            className={navClass}
            aria-label="Account"
            title={account ? `Account — ${account.email}` : 'Account'}
          >
            <UserIcon />
            <span className="nav__label">Account</span>
          </NavLink>
          <button
            type="button"
            className="nav__link sidebar__logout"
            onClick={() => {
              void handleLogout()
            }}
            aria-label="Sign out"
            title="Sign out"
          >
            <LogoutIcon />
            <span className="nav__label">Sign out</span>
          </button>
        </div>
      </aside>

      <nav className="bottom-nav" aria-label="Primary">
        <NavLink to="/" end className="bottom-nav__link">
          <TodayIcon />
          <span>Today</span>
        </NavLink>
        <NavLink to="/projects" className="bottom-nav__link">
          <ProjectsIcon />
          <span>Projects</span>
        </NavLink>
        <NavLink to="/tasks" className="bottom-nav__link">
          <TasksIcon />
          <span>Tasks</span>
        </NavLink>
        <span
          className="bottom-nav__link bottom-nav__link--disabled"
          aria-disabled="true"
          title={COMING_SOON}
        >
          <FocusIcon />
          <span>Focus</span>
        </span>
        <button
          type="button"
          className="bottom-nav__link"
          onClick={() => setMoreOpen(true)}
        >
          <MoreIcon />
          <span>More</span>
        </button>
      </nav>

      <dialog
        ref={moreRef}
        className="more-sheet"
        onClose={() => setMoreOpen(false)}
        onClick={(event) => {
          if (event.target === moreRef.current) {
            setMoreOpen(false)
          }
        }}
      >
        <div className="more-sheet__panel">
          <h2>More</h2>
          <ul className="more-sheet__list">
            {moreItems.map((item) => {
              const Icon = item.icon
              return (
                <li key={item.label}>
                  {item.enabled && item.to ? (
                    <Link
                      to={item.to}
                      className="more-sheet__item"
                      onClick={() => setMoreOpen(false)}
                    >
                      <Icon />
                      <span>{item.label}</span>
                    </Link>
                  ) : (
                    <span
                      className="more-sheet__item more-sheet__item--disabled"
                      aria-disabled="true"
                    >
                      <Icon />
                      <span>{item.label}</span>
                      <span className="more-sheet__soon">Soon</span>
                    </span>
                  )}
                </li>
              )
            })}
            <li>
              <Link
                to="/account"
                className="more-sheet__item"
                onClick={() => setMoreOpen(false)}
              >
                <UserIcon />
                <span>Account</span>
              </Link>
            </li>
          </ul>
          <div className="more-sheet__actions">
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => setMoreOpen(false)}
            >
              Close
            </button>
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => {
                void handleLogout()
              }}
            >
              <LogoutIcon size={16} />
              Sign out
            </button>
          </div>
        </div>
      </dialog>
    </>
  )
}
