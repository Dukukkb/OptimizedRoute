'use client'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Calendar, Clock, MapPin, Trash2, Edit, AlertCircle } from 'lucide-react'
import { Meeting } from './meeting-form'

interface MeetingListProps {
	meetings: Meeting[]
	onRemoveMeeting: (id: string) => void
	onEditMeeting?: (meeting: Meeting) => void
	currentTime?: Date
}

export function MeetingList({ meetings, onRemoveMeeting, onEditMeeting, currentTime = new Date() }: MeetingListProps) {
	const formatTime = (timeString: string) => {
		const [hours, minutes] = timeString.split(':')
		return `${hours}:${minutes}`
	}


	const isMeetingInProgress = (meeting: Meeting) => {
		const now = currentTime
		const today = now.toISOString().split('T')[0]
		const startDateTime = new Date(`${today}T${meeting.startTime}`)
		const endDateTime = new Date(`${today}T${meeting.endTime}`)
		
		return now >= startDateTime && now <= endDateTime
	}

	const isMeetingOverdue = (meeting: Meeting) => {
		const now = currentTime
		const today = now.toISOString().split('T')[0]
		const endDateTime = new Date(`${today}T${meeting.endTime}`)
		
		return now > endDateTime
	}

	const isMeetingUpcoming = (meeting: Meeting) => {
		const now = currentTime
		const today = now.toISOString().split('T')[0]
		const startDateTime = new Date(`${today}T${meeting.startTime}`)
		
		return now < startDateTime
	}

	const getMeetingStatus = (meeting: Meeting) => {
		if (isMeetingOverdue(meeting)) {
			return { status: 'overdue', label: 'Просрочено', color: 'text-red-600' }
		}
		if (isMeetingInProgress(meeting)) {
			return { status: 'in-progress', label: 'В процессе', color: 'text-blue-600' }
		}
		if (isMeetingUpcoming(meeting)) {
			return { status: 'upcoming', label: 'Предстоящее', color: 'text-green-600' }
		}
		return { status: 'unknown', label: 'Неизвестно', color: 'text-gray-600' }
	}

	const sortMeetings = (meetings: Meeting[]) => {
		return [...meetings].sort((a, b) => {
			// Сначала по времени начала
			const timeA = new Date(`2000-01-01T${a.startTime}`).getTime()
			const timeB = new Date(`2000-01-01T${b.startTime}`).getTime()
			
			if (timeA !== timeB) {
				return timeA - timeB
			}
			
			// Затем по приоритету (high > medium > low)
			const priorityOrder = { high: 3, medium: 2, low: 1 }
			return priorityOrder[b.priority] - priorityOrder[a.priority]
		})
	}

	if (meetings.length === 0) {
		return (
			<Card className="p-6">
				<div className="text-center text-muted-foreground">
					<Calendar className="mx-auto h-12 w-12 mb-4 opacity-50" />
					<p>Встречи не добавлены</p>
					<p className="text-sm">Добавьте встречи для планирования маршрута</p>
				</div>
			</Card>
		)
	}

	return (
		<Card className="p-6">
			<div className="mb-4">
				<h3 className="text-lg font-semibold flex items-center gap-2">
					<Calendar className="h-5 w-5" />
					Встречи ({meetings.length})
				</h3>
				<p className="text-sm text-muted-foreground">
					Встречи отсортированы по времени и приоритету
				</p>
			</div>

			<div className="space-y-3">
				{sortMeetings(meetings).map((meeting) => {
					const status = getMeetingStatus(meeting)
					
					return (
						<div
							key={meeting.id}
							className={`p-4 rounded-lg border transition-colors ${
								status.status === 'overdue' 
									? 'border-red-200 bg-red-50' 
									: status.status === 'in-progress'
									? 'border-blue-200 bg-blue-50'
									: 'border-border bg-card hover:bg-secondary/20'
							}`}
						>
							<div className="flex items-start justify-between">
								<div className="flex-1 min-w-0">
									<div className="mb-2">
										<h4 className="font-medium text-foreground truncate">
											{meeting.title}
										</h4>
									</div>

									<div className="space-y-1 text-sm text-muted-foreground">
										<div className="flex items-center gap-2">
											<MapPin className="h-4 w-4 flex-shrink-0" />
											<span className="truncate">{meeting.address}</span>
										</div>

										<div className="flex items-center gap-2">
											<Clock className="h-4 w-4 flex-shrink-0" />
											<span>
												{formatTime(meeting.startTime)} - {formatTime(meeting.endTime)}
											</span>
											<span className="text-xs">
												({meeting.duration} мин)
											</span>
										</div>

										{meeting.description && (
											<p className="text-xs mt-1 line-clamp-2">
												{meeting.description}
											</p>
										)}
									</div>

									<div className="flex items-center gap-2 mt-2">
										<span className={`text-xs font-medium ${status.color}`}>
											{status.status === 'overdue' && <AlertCircle className="inline h-3 w-3 mr-1" />}
											{status.label}
										</span>
									</div>
								</div>

								<div className="flex items-center gap-1 ml-2">
									{onEditMeeting && (
										<Button
											variant="ghost"
											size="sm"
											onClick={() => onEditMeeting(meeting)}
											className="h-8 w-8 p-0"
										>
											<Edit className="h-4 w-4" />
										</Button>
									)}
									<Button
										variant="ghost"
										size="sm"
										onClick={() => onRemoveMeeting(meeting.id)}
										className="h-8 w-8 p-0 text-destructive hover:bg-destructive/10 hover:text-destructive"
									>
										<Trash2 className="h-4 w-4" />
									</Button>
								</div>
							</div>
						</div>
					)
				})}
			</div>
		</Card>
	)
}
