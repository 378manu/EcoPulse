import { Badge } from '@/components/common/Badge'
import { cn } from '@/utils/cn'

export function DemoLabel({ className, size = 'sm', children = 'Demo data', ...props }) {
  return (
    <Badge variant="emerald" size={size} className={cn(className)} {...props}>
      {children}
    </Badge>
  )
}

export default DemoLabel
