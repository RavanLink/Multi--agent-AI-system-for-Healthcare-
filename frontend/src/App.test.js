import { render, screen } from '@testing-library/react';
import App from './App';

test('renders healthcare dashboard chat interface', () => {
  render(<App />);
  expect(screen.getByText(/healthcare dashboard/i)).toBeInTheDocument();
  expect(screen.getByText(/care assistant chat/i)).toBeInTheDocument();
  expect(screen.getByText(/model setup/i)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /fetch models/i })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /switch to .* mode/i })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /send/i })).toBeInTheDocument();
});
