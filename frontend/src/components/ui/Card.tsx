/**
 * Reusable Card Component
 *
 * Generic card container for consistent styling across the application.
 */

import React, { ReactNode } from 'react';

interface CardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className = '' }: CardProps) {
  return (
    <div className={`bg-white border border-slate-200 rounded-xl p-4 ${className}`}>
      {children}
    </div>
  );
}
