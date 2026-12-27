from dataclasses import dataclass

MAX_CORNER_GAP_M = 0.06
MAX_AREA_RATIO = 0.6


@dataclass(frozen=True)
class FoldScore:
    # Between the two corners that should meet. 0.34 m when the towel is flat
    corner_gap_m: float
    # Covered table area compared with the flat towel. 0.5 is a perfect fold
    area_ratio: float

    @property
    def is_folded(self) -> bool:
        return (
            self.corner_gap_m <= MAX_CORNER_GAP_M and self.area_ratio <= MAX_AREA_RATIO
        )
