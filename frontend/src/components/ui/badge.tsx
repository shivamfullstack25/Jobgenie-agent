import React from 'react';
export const Badge = React.forwardRef<HTMLSpanElement, React.HTMLAttributes<HTMLSpanElement> & { variant?: string }>(
  ({ children, ...props }, ref) => <span ref={ref} {...props}>{children}</span>
);
Badge.displayName = 'Badge'; 