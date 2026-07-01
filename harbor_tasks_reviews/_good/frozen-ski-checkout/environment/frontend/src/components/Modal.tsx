import React from 'react';

interface ModalProps { isOpen: boolean; onClose: () => void; title: string; children: React.ReactNode }

export function Modal({ isOpen, onClose, title, children }: ModalProps) {
  if (!isOpen) return null;
  return (
    <div data-testid="modal-overlay" onClick={onClose} style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div data-testid="modal" onClick={(e) => e.stopPropagation()} style={{ background: 'white', borderRadius: 8, padding: 24, minWidth: 400 }}>
        <h2>{title}</h2>
        {children}
        <button onClick={onClose}>Close</button>
      </div>
    </div>
  );
}
