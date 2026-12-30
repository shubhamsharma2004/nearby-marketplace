import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { App } from '@/app/App'
import { parseRequest } from '@/features/search/utils/parseRequest'
import { QueryProvider } from '@/app/providers/QueryProvider'

// Leaflet needs real layout, so the map itself is checked in a browser instead.
vi.mock('@/features/map/components/BusinessMap', () => ({ default: () => <div>map</div> }))

const PLACES = [
  { id: '1', label: 'Delhi, India', lat: 28.6, lon: 77.2 },
  { id: '2', label: 'Delhi, Ontario', lat: 42.8, lon: -80.5 },
]

function business(id: string, name: string) {
  return {
    id,
    name,
    category: 'cafe',
    kind: 'cafe',
    lat: 28.6,
    lon: 77.2,
    distance_m: 1250,
    address: null,
    phone: null,
    website: null,
    opening_hours: null,
    source_url: 'https://www.openstreetmap.org/node/1',
  }
}

const NEARBY = {
  results: [business('a', 'Blue Tokai'), business('b', 'Starbucks')],
  total: 2,
  truncated: false,
  interpretation: null,
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

const geocode = vi.fn<(url: URL) => Response | Promise<Response>>()
const nearby = vi.fn<(url: URL) => Response | Promise<Response>>()

beforeEach(() => {
  geocode.mockReset().mockImplementation(() => json({ results: PLACES }))
  nearby.mockReset().mockImplementation(() => json(NEARBY))
  vi.stubGlobal('fetch', async (path: string) => {
    const url = new URL(path, 'http://localhost')
    return url.pathname.endsWith('/geocode') ? geocode(url) : nearby(url)
  })
})

async function searchFor(text: string) {
  const user = userEvent.setup()
  render(<App />, { wrapper: QueryProvider })
  await user.type(screen.getByLabelText('Place or address'), text)
  await user.click(screen.getByRole('button', { name: 'Search' }))
  return user
}

describe('searching for a place', () => {
  it('shows businesses near the best match', async () => {
    await searchFor('Delhi')

    expect(await screen.findByText('Blue Tokai')).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Near Delhi, India' })).toBeVisible()
    expect(screen.getAllByText('1.3 km')).toHaveLength(2)
    expect(geocode).toHaveBeenCalledTimes(1) // no request per keystroke
  })

  it('lets the user switch to another match', async () => {
    const user = await searchFor('Delhi')
    await user.click(await screen.findByText(/Not the right place/))
    await user.click(screen.getByRole('button', { name: 'Delhi, Ontario' }))

    await waitFor(() =>
      expect(nearby.mock.lastCall?.[0].searchParams.get('lat')).toBe('42.8'),
    )
  })

  it('explains when no place matches', async () => {
    geocode.mockImplementation(() => json({ results: [] }))
    await searchFor('zzzz')
    expect(await screen.findByText('No place found for “zzzz”')).toBeVisible()
    expect(nearby).not.toHaveBeenCalled()
  })

  it('shows a loading state', async () => {
    nearby.mockImplementation(() => new Promise(() => {}))
    await searchFor('Delhi')
    expect(await screen.findByText('Loading nearby businesses')).toBeInTheDocument()
  })
})

describe('results', () => {
  it('shows the backend error and recovers on retry', async () => {
    nearby.mockImplementationOnce(() => json({ error: { message: 'Data is busy.' } }, 503))
    const user = await searchFor('Delhi')

    expect(await screen.findByRole('alert')).toHaveTextContent('Data is busy.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Blue Tokai')).toBeVisible()
  })

  it('explains an empty area', async () => {
    nearby.mockImplementation(() => json({ ...NEARBY, results: [], total: 0 }))
    await searchFor('Delhi')
    expect(await screen.findByText(/nothing listed here/)).toBeVisible()
  })

  it('requests again when filters change', async () => {
    const user = await searchFor('Delhi')
    await screen.findByText('Blue Tokai')
    await user.click(screen.getByRole('button', { name: 'Health' }))
    await user.selectOptions(screen.getByLabelText('Within'), '2 km')

    await waitFor(() => {
      const params = nearby.mock.lastCall?.[0].searchParams
      expect(params?.get('category')).toBe('health')
      expect(params?.get('radius')).toBe('2000')
    })
  })

  it('filters loaded results by name without a request', async () => {
    const user = await searchFor('Delhi')
    await user.type(await screen.findByLabelText('Filter these results by name'), 'star')
    expect(screen.getByText('Starbucks')).toBeVisible()
    expect(screen.queryByText('Blue Tokai')).not.toBeInTheDocument()
    expect(nearby).toHaveBeenCalledTimes(1)
  })
})

describe('plain-language search', () => {
  async function ask(what: string, where = '') {
    const user = userEvent.setup()
    render(<App />, { wrapper: QueryProvider })
    await user.type(screen.getByLabelText('What are you looking for?'), what)
    if (where) await user.type(screen.getByLabelText('Place or address'), where)
    await user.click(screen.getByRole('button', { name: 'Search' }))
    await screen.findByText('Blue Tokai')
    return user
  }
  const lastQuery = () => nearby.mock.lastCall?.[0].searchParams.get('q')

  it.each([
    ['pharmacies near me', { what: 'pharmacies', where: null, nearMe: true }],
    ['Nearest ATM', { what: 'ATM', where: null, nearMe: true }],
    ['cafes in Shibuya, Tokyo?', { what: 'cafes', where: 'Shibuya, Tokyo', nearMe: false }],
    ['near Covent Garden', { what: '', where: 'Covent Garden', nearMe: false }],
    ['indian food', { what: 'indian food', where: null, nearMe: false }],
  ])('understands %j', (text, expected) => {
    expect(parseRequest(text)).toEqual(expected)
  })

  it('searches near the typed place', async () => {
    await ask('pharmacies near me', 'Delhi')
    expect(geocode.mock.lastCall?.[0].searchParams.get('q')).toBe('Delhi')
    expect(lastQuery()).toBe('pharmacies')
  })

  it('takes the place from the request itself', async () => {
    await ask('cafes in Delhi')
    expect(geocode.mock.lastCall?.[0].searchParams.get('q')).toBe('Delhi')
    expect(lastQuery()).toBe('cafes')
    expect(screen.getByLabelText('Place or address')).toHaveValue('Delhi')
  })

  it('refreshes when only the request changes, without looking the place up again', async () => {
    const user = await ask('pharmacies', 'Delhi')
    const what = screen.getByLabelText('What are you looking for?')
    await user.clear(what)
    await user.type(what, 'gyms{Enter}')
    await waitFor(() => expect(lastQuery()).toBe('gyms'))
    expect(geocode).toHaveBeenCalledTimes(1)
  })

  it('lets a category replace the typed request', async () => {
    const user = await ask('pharmacies', 'Delhi')
    await user.click(screen.getByRole('button', { name: 'Hotels' }))
    await waitFor(() => expect(lastQuery()).toBeNull())
    expect(screen.getByLabelText('What are you looking for?')).toHaveValue('')
  })

  it('keeps the request when the distance changes', async () => {
    const user = await ask('pharmacies', 'Delhi')
    await user.selectOptions(screen.getByLabelText('Within'), '5 km')
    await waitFor(() =>
      expect(nearby.mock.lastCall?.[0].searchParams.get('radius')).toBe('5000'),
    )
    expect(lastQuery()).toBe('pharmacies')
  })

  it('says how the request was understood and what it cannot do', async () => {
    nearby.mockImplementation(() =>
      json({
        ...NEARBY,
        interpretation: { label: 'Hotels', text: 'quiet', ignored: ['cheap'], relaxed: true },
      }),
    )
    await ask('cheap quiet hotels', 'Delhi')
    expect(screen.getByText('Hotels: 2 results')).toBeVisible()
    expect(screen.getByText(/None mention “quiet”/)).toBeVisible()
    expect(screen.getByText(/can’t filter by “cheap”/)).toBeVisible()
  })
})

describe('device location', () => {
  it('is used when "near me" names no place', async () => {
    const getCurrentPosition = vi.fn((ok: PositionCallback) =>
      ok({ coords: { latitude: 1, longitude: 2 } } as GeolocationPosition),
    )
    vi.stubGlobal('navigator', { ...navigator, geolocation: { getCurrentPosition } })
    render(<App />, { wrapper: QueryProvider })
    await userEvent.type(
      screen.getByLabelText('What are you looking for?'),
      'pharmacies near me{Enter}',
    )
    await screen.findByText('Blue Tokai')
    expect(nearby.mock.lastCall?.[0].searchParams.get('q')).toBe('pharmacies')
    expect(geocode).not.toHaveBeenCalled()
  })

  it('sends a rounded position', async () => {
    vi.stubGlobal('navigator', {
      ...navigator,
      geolocation: {
        getCurrentPosition: (ok: PositionCallback) =>
          ok({ coords: { latitude: 28.61234567, longitude: 77.21234567 } } as GeolocationPosition),
      },
    })
    render(<App />, { wrapper: QueryProvider })
    screen.getByRole('button', { name: 'Use my location' }).click()

    expect(await screen.findByText('Blue Tokai')).toBeVisible()
    expect(nearby.mock.lastCall?.[0].searchParams.get('lat')).toBe('28.6123')
  })

  it('explains a denied permission', async () => {
    vi.stubGlobal('navigator', {
      ...navigator,
      geolocation: {
        getCurrentPosition: (_: PositionCallback, fail: PositionErrorCallback) =>
          fail({ code: 1 } as GeolocationPositionError),
      },
    })
    render(<App />, { wrapper: QueryProvider })
    screen.getByRole('button', { name: 'Use my location' }).click()
    expect(await screen.findByRole('alert')).toHaveTextContent('Location access is blocked')
  })
})
