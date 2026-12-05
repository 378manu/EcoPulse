import { useState, useCallback, useEffect, useRef } from 'react'
import { ChevronDown } from 'lucide-react'
import { cn } from '@/utils/cn'

export function Dropdown({
  trigger,
  children,
  align = 'right',
  className,
  triggerClassName,
  contentClassName,
  triggerLabel,
  open: controlledOpen,
  onOpenChange,
}) {
  const [open, setOpen] = useState(false)
  const isControlled = controlledOpen !== undefined
  const menuRef = useRef(null)
  const triggerRef = useRef(null)

  const effectiveOpen = isControlled ? controlledOpen : open

  const toggle = useCallback(() => {
    const nextOpen = !effectiveOpen
    if (!isControlled) setOpen(nextOpen)
    onOpenChange?.(nextOpen)
  }, [effectiveOpen, isControlled, onOpenChange])

  const close = useCallback(() => {
    if (!isControlled) setOpen(false)
    onOpenChange?.(false)
  }, [isControlled, onOpenChange])

  useEffect(() => {
    const handleClick = (event) => {
      if (
        menuRef.current &&
        !menuRef.current.contains(event.target) &&
        triggerRef.current &&
        !triggerRef.current.contains(event.target)
      ) {
        close()
      }
    }
    document.addEventListener('mousedown', handleClick)
    return () => document.removeEventListener('mousedown', handleClick)
  }, [close])

  return (
    <div
      className={cn('relative inline-block', className)}
      onMouseLeave={close}
    >
      <div
        ref={triggerRef}
        className={cn('flex items-center gap-2', triggerClassName)}
        onClick={toggle}
        role="button"
        tabIndex={0}
        aria-haspopup="menu"
        aria-expanded={effectiveOpen}
        aria-label={triggerLabel}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            toggle()
          } else if (e.key === 'Escape') {
            close()
            triggerRef.current?.focus()
          }
        }}
      >
        {trigger}
        <ChevronDown className="w-4 h-4 text-text-secondary" />
      </div>
      {effectiveOpen && (
        <div
          ref={menuRef}
          className={cn(
            'absolute z-50 mt-2 w-56 rounded-xl border border-border-subtle bg-surface shadow-elevated',
            align === 'right' ? 'right-0' : 'left-0',
            contentClassName
          )}
          role="menu"
          onClick={(event) => {
            if (event.target.closest('[role="menuitem"]')) close()
          }}
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              close()
              triggerRef.current?.focus()
            }
          }}
          onMouseLeave={close}
        >
          {children}
        </div>
      )}
    </div>
  )
}

export function DropdownItem({
  href,
  onClick,
  className,
  children,
  active = false,
  ...props
}) {
  const handleClick = (e) => {
    if (onClick) {
      if (href) e.preventDefault()
      onClick()
    }
  }
  const itemClassName = cn(
    'flex items-center gap-2 w-full min-h-[44px] sm:min-h-[36px] rounded-lg px-3 py-2 text-xs text-text-primary transition-colors',
    active ? 'bg-accent-light font-semibold text-text-primary' : 'hover:bg-accent-light/60 text-text-primary',
    className
  )

  if (href) {
    return (
      <a href={href} onClick={handleClick} className={itemClassName} role="menuitem" {...props}>
        {children}
      </a>
    )
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      className={itemClassName}
      role="menuitem"
      {...props}
    >
      {children}
    </button>
  )
}

export function DropdownSeparator({ className }) {
  return (
    <div className={cn('mx-2 h-[1px] bg-border-subtle my-1', className)} role="separator" />
  )
}

export default Dropdown
