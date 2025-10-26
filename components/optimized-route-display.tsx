'use client'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Clock, MapPin, Navigation, TrendingDown } from 'lucide-react'
import { toast } from 'sonner'
import { MeetingSchedule } from './meeting-schedule'

interface Address {
	id: string
	address: string
	coordinates?: [number, number]
}

interface OptimizedRouteDisplayProps {
	route: Address[]
	totalDistance?: number
	totalTime?: number
	savings?: {
		distance: number
		time: number
	}
	meetingsSchedule?: Array<{
		meeting_id: string
		address: string
		start_time: string
		end_time: string
		estimated_arrival: string
		status: 'on_time' | 'late' | 'early'
	}>
}

export function OptimizedRouteDisplay({
	route,
	totalDistance,
	totalTime,
	savings,
	meetingsSchedule,
}: OptimizedRouteDisplayProps) {
	if (route.length === 0) {
		return null
	}

	// Функция для открытия маршрута в Яндекс.Картах
	const openInYandexMaps = () => {
		// Проверяем, что у всех точек есть координаты
		const routeWithCoords = route.filter(
			addr => addr.coordinates && addr.coordinates.length === 2
		)

		if (routeWithCoords.length < 2) {
			toast.error('Не удалось построить маршрут: недостаточно координат')
			return
		}

		if (routeWithCoords.length < route.length) {
			toast.warning('Некоторые адреса без координат будут пропущены')
		}

		// Формируем URL для Яндекс.Карт
		// Формат: https://yandex.ru/maps/?rtext=lat1,lon1~lat2,lon2~lat3,lon3&rtt=auto
		const points = routeWithCoords
			.map(addr => `${addr.coordinates![0]},${addr.coordinates![1]}`)
			.join('~')

		const yandexMapsUrl = `https://yandex.ru/maps/?rtext=${points}&rtt=auto`

		// Открываем в новой вкладке
		window.open(yandexMapsUrl, '_blank')
		toast.success('Маршрут открыт в Яндекс.Картах!')
	}

	return (
		<div className='space-y-4'>
			{/* Stats Cards */}
			{(totalDistance || totalTime || savings) && (
				<div className='grid gap-3 sm:grid-cols-3'>
					{totalDistance && (
						<Card className='p-3'>
							<div className='flex items-center gap-2'>
								<MapPin className='h-4 w-4 text-primary' />
								<div>
									<p className='text-xs text-muted-foreground'>Расстояние</p>
									<p className='text-lg font-semibold'>
										{(totalDistance / 1000).toFixed(1)} км
									</p>
								</div>
							</div>
						</Card>
					)}
					{totalTime && (
						<Card className='p-3'>
							<div className='flex items-center gap-2'>
								<Clock className='h-4 w-4 text-primary' />
								<div>
									<p className='text-xs text-muted-foreground'>Время</p>
									<p className='text-lg font-semibold'>
										{Math.round(totalTime / 60)} мин
									</p>
								</div>
							</div>
						</Card>
					)}
					{savings && (
						<Card className='p-3'>
							<div className='flex items-center gap-2'>
								<TrendingDown className='h-4 w-4 text-green-500' />
								<div>
									<p className='text-xs text-muted-foreground'>Экономия</p>
									<p className='text-lg font-semibold text-green-500'>
										{Math.round(savings.time / 60)} мин
									</p>
								</div>
							</div>
						</Card>
					)}
				</div>
			)}

			{/* Open in Yandex Maps Button */}
			<Button
				onClick={openInYandexMaps}
				className='w-full'
				variant='default'
				size='lg'
			>
				<Navigation className='mr-2 h-5 w-5' />
				Открыть маршрут в Яндекс.Навигаторе
			</Button>

			{/* Route Steps */}
			<div>
				<h4 className='mb-3 text-sm font-semibold text-foreground'>
					Оптимизированный маршрут:
				</h4>
				<div className='space-y-2'>
					{route.map((addr, index) => (
						<div
							key={addr.id}
							className='flex items-center gap-3 rounded-lg bg-accent p-3'
						>
							<div className='flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground'>
								{index + 1}
							</div>
							<div className='flex-1'>
								<div className='truncate text-sm font-medium text-accent-foreground'>
									{addr.address}
								</div>
								{index < route.length - 1 && (
									<div className='mt-1 flex items-center gap-1 text-xs text-muted-foreground'>
										<MapPin className='h-3 w-3' />
										<span>Следующая точка</span>
									</div>
								)}
							</div>
						</div>
					))}
				</div>
			</div>

			{/* Meeting Schedule */}
			{meetingsSchedule && meetingsSchedule.length > 0 && (
				<div className='mt-6'>
					<MeetingSchedule schedule={meetingsSchedule} />
				</div>
			)}
		</div>
	)
}
