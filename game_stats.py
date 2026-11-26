from pathlib import Path


HIGH_SCORE_FILE = Path(__file__).with_name("high_score.txt")


class GameStats:
	"""Track statistics for Alien Invasion."""

	def __init__(self, ai_game):
		"""Initialize statistics."""
		self.settings = ai_game.settings
		self.high_score = self._load_high_score()
		self.reset_stats()
		self.game_active = False

	def _load_high_score(self):
		"""Load the all-time high score, or start at zero for a new game."""
		try:
			return int(HIGH_SCORE_FILE.read_text(encoding="utf-8").strip())
		except FileNotFoundError:
			return 0

	def save_high_score(self):
		"""Write the all-time high score to disk."""
		HIGH_SCORE_FILE.write_text(f"{self.high_score}\n", encoding="utf-8")

	def reset_stats(self):
		"""Initialize statistics that can change during the game."""
		self.ships_left = self.settings.ship_limit
		self.score = 0
		self.level = 1