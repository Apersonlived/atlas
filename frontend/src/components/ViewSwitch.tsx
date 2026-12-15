import { NavLink } from 'react-router-dom'

export function ViewSwitch() {
  return (
    <nav className="view-switch" aria-label="Today and overview">
      <NavLink
        to="/"
        end
        className={({ isActive }) =>
          isActive ? 'view-switch__item view-switch__item--active' : 'view-switch__item'
        }
      >
        Today
      </NavLink>
      <NavLink
        to="/overview"
        className={({ isActive }) =>
          isActive ? 'view-switch__item view-switch__item--active' : 'view-switch__item'
        }
      >
        Overview
      </NavLink>
    </nav>
  )
}
