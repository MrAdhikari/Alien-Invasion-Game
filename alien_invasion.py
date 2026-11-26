import random
import sys
from time import sleep
import pygame

from settings import Settings
from game_stats import GameStats
from button import Button
from scoreboard import Scoreboard
from ship import Ship
from bullet import Bullet
from alien_bullet import AlienBullet
from alien import Alien


class AlienInvasion:
	"""Overall class to manage game assets and behavior."""

	ALIEN_FIRE_EVENT = pygame.USEREVENT + 1

	def __init__(self):
		"""Initialize the game, and create game resources."""
		pygame.init()

		self.settings = Settings()

		self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
		self.settings.screen_width = self.screen.get_rect().width
		self.settings.screen_height = self.screen.get_rect().height
		pygame.display.set_caption("Alien Invasion")

		self.stats = GameStats(self)
		self.sb = Scoreboard(self)
		self.ship = Ship(self)
		self.bullets = pygame.sprite.Group()
		self.alien_bullets = pygame.sprite.Group()
		self.aliens = pygame.sprite.Group()
		self._create_fleet()
		self.play_button = Button(self, "Play")
		pygame.time.set_timer(
			self.ALIEN_FIRE_EVENT, self.settings.alien_fire_interval
		)

		# Set the background color.
		self.bg_color = self.settings.bg_color	

	def run_game(self):
		"""Start the main loop for the game."""
		while True:

			self._check_events()
			if self.stats.game_active:
				self.ship.update()
				self._update_bullets()
				self._update_aliens()
				self._update_alien_bullets()
			self._update_screen()

	def _update_bullets(self):
		"""Update position of bullets and get rid of old bullets."""
		self.bullets.update()
		for bullet in self.bullets.copy():
			if bullet.rect.bottom <= 0:
				self.bullets.remove(bullet)
		self._check_bullet_alien_collisions()

	def _check_bullet_alien_collisions(self):
		"""Respond to bullet-alien collisions."""
		collisions = pygame.sprite.groupcollide(
			self.bullets, self.aliens, True, True
		)
		if collisions:
			for aliens in collisions.values():
				self.stats.score += self.settings.alien_points * len(aliens)
			self.sb.prep_score()
			self.sb.check_high_score()
		if not self.aliens:
			self._start_new_level()

	def _start_new_level(self):
		"""Start the next level after the current fleet is destroyed."""
		self.bullets.empty()
		self.alien_bullets.empty()
		self._create_fleet()
		self.settings.increase_speed()
		self.stats.level += 1
		self.sb.prep_level()

	def _update_aliens(self):
		"""Check for fleet edges, then update all alien positions."""
		self._check_fleet_edges()
		self.aliens.update()
		if pygame.sprite.spritecollideany(self.ship, self.aliens):
			self._ship_hit()
		self._check_aliens_bottom()

	def _check_aliens_bottom(self):
		"""Check if any aliens have reached the bottom of the screen."""
		screen_rect = self.screen.get_rect()
		for alien in self.aliens.sprites():
			if alien.rect.bottom >= screen_rect.bottom:
				self._ship_hit()
				break

	def _ship_hit(self):
		"""Respond to the ship being hit by an alien."""
		self.alien_bullets.empty()
		if self.stats.ships_left > 0:
			self.stats.ships_left -= 1
			self.sb.prep_ships()
			self.aliens.empty()
			self.bullets.empty()
			self._create_fleet()
			self.ship.center_ship()
			sleep(0.5)
		else:
			self.stats.game_active = False
			pygame.mouse.set_visible(True)

	def _update_alien_bullets(self):
		"""Move alien bullets, remove old ones, and handle ship hits."""
		self.alien_bullets.update()
		for bullet in self.alien_bullets.copy():
			if bullet.rect.top >= self.screen.get_rect().bottom:
				self.alien_bullets.remove(bullet)
		if pygame.sprite.spritecollide(self.ship, self.alien_bullets, True):
			self._ship_hit()

	def _fire_alien_bullet(self):
		"""Have a randomly selected alien fire a bullet."""
		if self.stats.game_active and self.aliens:
			alien = random.choice(self.aliens.sprites())
			self.alien_bullets.add(AlienBullet(self, alien))

	def _check_fleet_edges(self):
		"""Respond appropriately if any aliens have reached an edge."""
		for alien in self.aliens.sprites():
			if alien.check_edges():
				self._change_fleet_direction()
				break

	def _change_fleet_direction(self):
		"""Drop the entire fleet and change the fleet's direction."""
		for alien in self.aliens.sprites():
			alien.rect.y += self.settings.fleet_drop_speed
		self.settings.fleet_direction *= -1

	def _create_fleet(self):
		"""Create the fleet of aliens."""
		alien = Alien(self)
		alien_width, alien_height = alien.rect.size
		available_space_x = self.settings.screen_width - (2 * alien_width)
		number_aliens_x = available_space_x // (2 * alien_width)

		ship_height = self.ship.rect.height
		available_space_y = (
			self.settings.screen_height - (3 * alien_height) - ship_height
		)
		number_rows = available_space_y // (2 * alien_height)

		for row_number in range(number_rows):
			for alien_number in range(number_aliens_x):
				self._create_alien(alien_number, row_number)

	def _create_alien(self, alien_number, row_number):
		"""Create an alien and place it in the row."""
		alien = Alien(self)
		alien_width, alien_height = alien.rect.size
		alien.x = alien_width + 2 * alien_width * alien_number
		alien.rect.x = alien.x
		alien.rect.y = alien_height + 2 * alien_height * row_number
		self.aliens.add(alien)

	# Redraw the screen during each pass through the loop.
	def _update_screen(self):

		"""Update images on the screen, and flip to the new screen."""
		self.screen.fill(self.settings.bg_color)
		self.ship.blitme()
		for bullet in self.bullets.sprites():
			bullet.draw_bullet()
		for bullet in self.alien_bullets.sprites():
			bullet.draw_bullet()
		self.aliens.draw(self.screen)
		self.sb.show_score()
		if not self.stats.game_active:
			self.play_button.draw_button()

		pygame.display.flip()

	def _check_events(self):
		"""Respond to keypresses and mouse events."""
		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				self._quit_game()
			elif event.type == pygame.MOUSEBUTTONDOWN:
				mouse_pos = pygame.mouse.get_pos()
				self._check_play_button(mouse_pos)
			elif event.type == self.ALIEN_FIRE_EVENT:
				self._fire_alien_bullet()
			elif event.type == pygame.KEYDOWN:
				self._check_keydown_events(event)
			elif event.type == pygame.KEYUP:
				self._check_keyup_events(event)

	def _check_play_button(self, mouse_pos):
		"""Start a new game when the player clicks the Play button."""
		button_clicked = self.play_button.rect.collidepoint(mouse_pos)
		if button_clicked and not self.stats.game_active:
			self._start_game()

	def _start_game(self):
		"""Reset game state and start a new game."""
		self.settings.initialize_dynamic_settings()
		self.stats.reset_stats()
		self.stats.game_active = True
		self.aliens.empty()
		self.bullets.empty()
		self.alien_bullets.empty()
		self._create_fleet()
		self.ship.center_ship()
		self.sb.prep_images()
		pygame.mouse.set_visible(False)

	def _quit_game(self):
		"""Save the high score before exiting."""
		self.stats.save_high_score()
		sys.exit()

	def _check_keydown_events(self, event):
		"""Respond to keypresses."""
		if event.key == pygame.K_RIGHT:
			self.ship.moving_right = True
		elif event.key == pygame.K_LEFT:
			self.ship.moving_left = True
		elif event.key == pygame.K_q:
			self._quit_game()
		elif event.key == pygame.K_SPACE:
			self._fire_bullet()

	def _fire_bullet(self):
		"""Create a new bullet and add it to the bullets group."""
		if len(self.bullets) < self.settings.bullets_allowed:
			new_bullet = Bullet(self)
			self.bullets.add(new_bullet)

	def _check_keyup_events(self, event):
		"""Respond to key releases."""
		if event.key == pygame.K_RIGHT:
			self.ship.moving_right = False
		elif event.key == pygame.K_LEFT:
			self.ship.moving_left = False

if __name__ == '__main__':
	# Make a game instance, and run the game.
	ai = AlienInvasion()
	ai.run_game()