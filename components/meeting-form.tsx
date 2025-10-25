'use client'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Calendar, Clock, MapPin, Plus, X } from 'lucide-react'
import { useState } from 'react'

export interface Meeting {
	id: string
	address: string
	title: string
	description?: string
	startTime: string
	endTime: string
	duration: number // в минутах
	priority: 'medium' // Убираем выбор приоритета
	coordinates?: [number, number]
}

interface MeetingFormProps {
	onAddMeeting: (meeting: Omit<Meeting, 'id'>) => void
	onClose: () => void
	editingMeeting?: Meeting | null
}

export function MeetingForm({ onAddMeeting, onClose, editingMeeting }: MeetingFormProps) {
	const [formData, setFormData] = useState({
		address: editingMeeting?.address || '',
		title: editingMeeting?.title || '',
		description: editingMeeting?.description || '',
		startTime: editingMeeting?.startTime || '',
		endTime: editingMeeting?.endTime || '',
		priority: editingMeeting?.priority || 'medium' as const,
	})

	const [errors, setErrors] = useState<Record<string, string>>({})

	const validateForm = () => {
		const newErrors: Record<string, string> = {}

		if (!formData.address.trim()) {
			newErrors.address = 'Адрес обязателен'
		}

		if (!formData.title.trim()) {
			newErrors.title = 'Название встречи обязательно'
		}

		if (!formData.startTime) {
			newErrors.startTime = 'Время начала обязательно'
		}

		if (!formData.endTime) {
			newErrors.endTime = 'Время окончания обязательно'
		}

		if (formData.startTime && formData.endTime) {
			const start = new Date(`2000-01-01T${formData.startTime}`)
			const end = new Date(`2000-01-01T${formData.endTime}`)
			
			if (start >= end) {
				newErrors.endTime = 'Время окончания должно быть позже времени начала'
			}
		}

		setErrors(newErrors)
		return Object.keys(newErrors).length === 0
	}

	const calculateDuration = (startTime: string, endTime: string) => {
		const start = new Date(`2000-01-01T${startTime}`)
		const end = new Date(`2000-01-01T${endTime}`)
		return Math.round((end.getTime() - start.getTime()) / (1000 * 60))
	}

	const handleSubmit = (e: React.FormEvent) => {
		e.preventDefault()
		
		if (!validateForm()) {
			return
		}

		const duration = calculateDuration(formData.startTime, formData.endTime)
		
		if (editingMeeting) {
			// Обновляем существующую встречу
			onAddMeeting({
				...editingMeeting,
				address: formData.address.trim(),
				title: formData.title.trim(),
				description: formData.description.trim() || undefined,
				startTime: formData.startTime,
				endTime: formData.endTime,
				duration,
				priority: formData.priority,
			})
		} else {
			// Добавляем новую встречу
			onAddMeeting({
				address: formData.address.trim(),
				title: formData.title.trim(),
				description: formData.description.trim() || undefined,
				startTime: formData.startTime,
				endTime: formData.endTime,
				duration,
				priority: formData.priority,
			})
		}

		// Сброс формы
		setFormData({
			address: '',
			title: '',
			description: '',
			startTime: '',
			endTime: '',
			priority: 'medium',
		})
		setErrors({})
		onClose()
	}

	const handleTimeChange = (field: 'startTime' | 'endTime', value: string) => {
		setFormData(prev => ({ ...prev, [field]: value }))
		
		// Автоматически обновляем время окончания при изменении времени начала
		if (field === 'startTime' && formData.endTime) {
			const start = new Date(`2000-01-01T${value}`)
			const end = new Date(`2000-01-01T${formData.endTime}`)
			
			if (start >= end) {
				// Добавляем 1 час к времени начала
				const newEnd = new Date(start.getTime() + 60 * 60 * 1000)
				const newEndTime = newEnd.toTimeString().slice(0, 5)
				setFormData(prev => ({ ...prev, endTime: newEndTime }))
			}
		}
	}

	return (
		<Card className="p-4">
			<div className="mb-4 flex items-center justify-between">
				<h3 className="text-lg font-semibold flex items-center gap-2">
					<Calendar className="h-5 w-5" />
					{editingMeeting ? 'Редактировать встречу' : 'Добавить встречу'}
				</h3>
				<Button variant="ghost" size="sm" onClick={onClose}>
					<X className="h-4 w-4" />
				</Button>
			</div>

			<form onSubmit={handleSubmit} className="space-y-4">
				<div>
					<Label htmlFor="title" className="text-sm font-medium">
						Название встречи *
					</Label>
					<Input
						id="title"
						placeholder="Например: Встреча с клиентом"
						value={formData.title}
						onChange={(e) => setFormData(prev => ({ ...prev, title: e.target.value }))}
						className={errors.title ? 'border-red-500' : ''}
					/>
					{errors.title && <p className="text-sm text-red-500 mt-1">{errors.title}</p>}
				</div>

				<div>
					<Label htmlFor="address" className="text-sm font-medium">
						Адрес *
					</Label>
					<Input
						id="address"
						placeholder="Введите адрес встречи"
						value={formData.address}
						onChange={(e) => setFormData(prev => ({ ...prev, address: e.target.value }))}
						className={errors.address ? 'border-red-500' : ''}
					/>
					{errors.address && <p className="text-sm text-red-500 mt-1">{errors.address}</p>}
				</div>

				<div>
					<Label htmlFor="description" className="text-sm font-medium">
						Описание (необязательно)
					</Label>
					<Textarea
						id="description"
						placeholder="Дополнительная информация о встрече"
						value={formData.description}
						onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
						rows={2}
					/>
				</div>

				<div className="grid grid-cols-2 gap-4">
					<div>
						<Label htmlFor="startTime" className="text-sm font-medium">
							Время начала *
						</Label>
						<Input
							id="startTime"
							type="time"
							value={formData.startTime}
							onChange={(e) => handleTimeChange('startTime', e.target.value)}
							className={errors.startTime ? 'border-red-500' : ''}
						/>
						{errors.startTime && <p className="text-sm text-red-500 mt-1">{errors.startTime}</p>}
					</div>

					<div>
						<Label htmlFor="endTime" className="text-sm font-medium">
							Время окончания *
						</Label>
						<Input
							id="endTime"
							type="time"
							value={formData.endTime}
							onChange={(e) => handleTimeChange('endTime', e.target.value)}
							className={errors.endTime ? 'border-red-500' : ''}
						/>
						{errors.endTime && <p className="text-sm text-red-500 mt-1">{errors.endTime}</p>}
					</div>
				</div>


				{formData.startTime && formData.endTime && (
					<div className="p-3 bg-secondary/20 rounded-lg">
						<p className="text-sm text-muted-foreground">
							<Clock className="inline h-4 w-4 mr-1" />
							Продолжительность: {calculateDuration(formData.startTime, formData.endTime)} минут
						</p>
					</div>
				)}

				<div className="flex gap-2 pt-4">
					<Button type="submit" className="flex-1">
						<Plus className="mr-2 h-4 w-4" />
						{editingMeeting ? 'Обновить встречу' : 'Добавить встречу'}
					</Button>
					<Button type="button" variant="outline" onClick={onClose}>
						Отмена
					</Button>
				</div>
			</form>
		</Card>
	)
}
