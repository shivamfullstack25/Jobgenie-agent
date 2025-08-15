import React from 'react';
export const Label = React.forwardRef<HTMLLabelElement, React.LabelHTMLAttributes<HTMLLabelElement>>(
  ({ children, ...props }, ref) => <label ref={ref} {...props}>{children}</label>
);
Label.displayName = 'Label'; 