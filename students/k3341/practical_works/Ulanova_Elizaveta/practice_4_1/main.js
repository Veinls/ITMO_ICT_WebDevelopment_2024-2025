const warriors = [
  { id: 1, name: 'Алексей', race: 's', level: 2 },
  { id: 2, name: 'Мария', race: 'd', level: 5 },
  { id: 3, name: 'Ирина', race: 't', level: 8 },
]

const list = document.querySelector('#list')
const search = document.querySelector('#search')
const race = document.querySelector('#race')
const form = document.querySelector('#form')

function render() {
  const filtered = warriors
    .filter((warrior) => warrior.name.toLowerCase().includes(search.value.toLowerCase()))
    .filter((warrior) => !race.value || warrior.race === race.value)
    .sort((a, b) => a.name.localeCompare(b.name, 'ru'))

  list.replaceChildren()
  if (!filtered.length) list.textContent = 'Ничего не найдено'

  for (const warrior of filtered) {
    const row = document.createElement('p')
    const remove = document.createElement('button')

    row.textContent = `${warrior.name} · ${warrior.race} · уровень ${warrior.level} `
    remove.textContent = 'Удалить'
    remove.addEventListener('click', () => {
      warriors.splice(warriors.findIndex((item) => item.id === warrior.id), 1)
      render()
    })
    row.append(remove)
    list.append(row)
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault()
  const values = new FormData(form)
  const level = Number(values.get('level'))

  if (!Number.isInteger(level) || level < 0) return
  warriors.push({ id: Date.now(), name: values.get('name').trim(), race: values.get('race'), level })
  form.reset()
  render()
})

search.addEventListener('input', render)
race.addEventListener('change', render)
render()
