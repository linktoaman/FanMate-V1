import { expect, jest, test } from '@jest/globals';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';

jest.mock('react-dom/client', () => ({ createRoot: jest.fn() }));

test('mounts the FanMate heading in the page root', () => {
  const container = {};
  const render = jest.fn();
  const getElementById = jest.fn().mockReturnValue(container);
  createRoot.mockReturnValue({ render });
  globalThis.document = { getElementById };

  try {
    jest.requireActual('./main.jsx');
    expect(getElementById).toHaveBeenCalledWith('root');
    expect(createRoot).toHaveBeenCalledWith(container);
    expect(render).toHaveBeenCalledTimes(1);
    const [[tree]] = render.mock.calls;
    expect(renderToStaticMarkup(tree)).toContain('<h1>FanMate</h1>');
  } finally {
    delete globalThis.document;
  }
});
