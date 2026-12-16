import type { ReactNode } from 'react'

interface IconProps {
  size?: number
}

function BaseIcon({ size = 20, children }: IconProps & { children: ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  )
}

export function AtlasMarkIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      {/* An open atlas: a map with a route toward one destination. */}
      <path d="M4 6.8c2.5-1 5-1 8 .2 3-1.2 5.5-1.2 8-.2v11c-2.5-1-5-1-8 .2-3-1.2-5.5-1.2-8-.2z" />
      <path d="M7.5 14.2c1.4-1.7 2.7-3 4.3-3.8 1-.5 2.3-.7 3.7-.8" />
      <circle cx="15.8" cy="9.3" r="1.15" fill="currentColor" stroke="none" />
    </BaseIcon>
  )
}

export function TodayIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </BaseIcon>
  )
}

export function ProjectsIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2h7.5A2.5 2.5 0 0 1 21 9.5v7a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5z" />
    </BaseIcon>
  )
}

export function TasksIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <rect x="4" y="4" width="16" height="16" rx="4" />
      <path d="m8.5 12 2.5 2.5 4.5-5" />
    </BaseIcon>
  )
}

export function FocusIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1" />
    </BaseIcon>
  )
}

export function ReflectIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M6 3h11a2 2 0 0 1 2 2v16H8a2 2 0 0 1-2-2z" />
      <path d="M6 3v18" />
      <path d="M10 8h5M10 12h5" />
    </BaseIcon>
  )
}

export function InboxIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M5 5h14l2 8v6H3v-6z" />
      <path d="M3 13h5l2 3h4l2-3h5" />
    </BaseIcon>
  )
}

export function CalendarIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <rect x="3" y="5" width="18" height="16" rx="3" />
      <path d="M8 3v4M16 3v4M3 10h18" />
    </BaseIcon>
  )
}

export function SettingsIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H2.8v-4H3a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1a1.7 1.7 0 0 0 1.9.3A1.7 1.7 0 0 0 10 3V2.8h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z" />
    </BaseIcon>
  )
}

export function UserIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4.5 20a7.5 7.5 0 0 1 15 0" />
    </BaseIcon>
  )
}

export function LogoutIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4" />
      <path d="M15 8l4 4-4 4M19 12H9" />
    </BaseIcon>
  )
}

export function PlusIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M12 5v14M5 12h14" />
    </BaseIcon>
  )
}

export function KebabIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="12" cy="5" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="12" cy="19" r="1.4" fill="currentColor" stroke="none" />
    </BaseIcon>
  )
}

export function CheckIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="m5 12 4 4L19 6" />
    </BaseIcon>
  )
}

export function CloseIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M6 6l12 12M18 6 6 18" />
    </BaseIcon>
  )
}

export function StarIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M12 4.2l2.3 4.7 5.2.8-3.8 3.7.9 5.2-4.6-2.5-4.6 2.5.9-5.2L4.5 9.7l5.2-.8z" />
    </BaseIcon>
  )
}

export function ChevronDownIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="m6 9 6 6 6-6" />
    </BaseIcon>
  )
}

export function MoreIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <circle cx="5" cy="12" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none" />
      <circle cx="19" cy="12" r="1.4" fill="currentColor" stroke="none" />
    </BaseIcon>
  )
}

export function ArrowLeftIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M19 12H5m6-7-7 7 7 7" />
    </BaseIcon>
  )
}

export function AlertIcon({ size }: IconProps) {
  return (
    <BaseIcon size={size}>
      <path d="M12 4 3 20h18z" />
      <path d="M12 10v4M12 17h.01" />
    </BaseIcon>
  )
}

export function SproutArt({ size = 84 }: IconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M32 54V30" />
      <path d="M32 38c-8 0-13-4-13-12 8 0 13 4 13 12Z" />
      <path d="M32 32c7 0 11-3.5 11-10-7 0-11 3.5-11 10Z" />
      <path d="M22 54h20" />
      <path d="M46 18l2-4 2 4 4 2-4 2-2 4-2-4-4-2Z" />
    </svg>
  )
}
