/** يصدّر كل بنود الدفتر (بالترتيب الزمني) كـ JSON — يُستخدم لتوليد ملف Word للنسخ اليدوي */
import { DEFAULT_ACCOUNTS } from '../src/lib/accounts'
import { expenseItems } from '../src/lib/expenses'
import { ORIGINAL_JOURNAL, ORIGINAL_TOTAL_HALALA } from '../src/lib/seed'
import type { Entry } from '../src/lib/types'

const entries: Entry[] = ORIGINAL_JOURNAL.map((d, i) => ({ ...d, id: String(i), number: d.number ?? i + 1, createdAt: '', updatedAt: '', sync: 'synced' }))
const items = expenseItems(entries, DEFAULT_ACCOUNTS)
const SHORT: Record<string, string> = { livestock: 'حلال', feed: 'أعلاف', transport: 'نقل وبنزين', wages: 'العامل', vet: 'علاج', equipment: 'معدات', maintenance: 'صيانة', rent: 'إيجار', well: 'بئر', misc: 'متنوعة' }
const total = items.reduce((s, i) => s + i.amount, 0)
if (total !== ORIGINAL_TOTAL_HALALA) throw new Error('المجموع غير مطابق')
console.log(JSON.stringify({ total, items: items.map((i) => ({ date: i.date, label: i.note || i.description, cat: SHORT[i.accountId] ?? '', amount: i.amount })) }))
