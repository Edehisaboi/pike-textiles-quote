from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError


class ConfigError(Exception):
    pass


class Material(BaseModel):
    code: str
    name: str
    price_per_m2: Decimal
    handling_factor: Decimal
    colours: list[str]


class MaterialsFile(BaseModel):
    materials: list[Material]


class ProductionFile(BaseModel):
    machine_rate_per_hour: Decimal
    labour_rate_per_hour: Decimal
    setup_minutes_per_distinct_swatch: Decimal
    cutting_seconds_per_swatch: Decimal
    finishing_seconds_per_swatch: Decimal
    assembly_minutes_per_book: Decimal
    quality_check_minutes_per_book: Decimal
    sorting_minutes_per_extra_material: Decimal


class Cover(BaseModel):
    name: str
    setup: Decimal
    per_book: Decimal


class Labels(BaseModel):
    name: str
    setup: Decimal
    per_swatch: Decimal


class ExtrasFile(BaseModel):
    covers: list[Cover]
    labels: Labels


class CommercialFile(BaseModel):
    margin_percent: Decimal
    rush_surcharge_percent: Decimal
    standard_lead_time_days: int
    minimum_lead_time_days: int
    quote_valid_days: int
    shipping: dict[str, Decimal]


class RulesFile(BaseModel):
    max_swatches_per_book: int
    min_books: int
    max_books: int
    swatch_sizes_cm: list[int]


class PikeConfig(BaseModel):
    materials: list[Material]
    production: ProductionFile
    extras: ExtrasFile
    commercial: CommercialFile
    rules: RulesFile

    def material(self, code: str) -> Material | None:
        return next((m for m in self.materials if m.code == code), None)

    def cover(self, name: str) -> Cover | None:
        return next((c for c in self.extras.covers if c.name == name), None)


class ConfigRepository(ABC):
    @abstractmethod
    def get(self) -> PikeConfig: ...


class YamlConfigRepository(ConfigRepository):
    def __init__(self, folder: Path | str):
        self.folder = Path(folder)
        self._stamp = None
        self._config = None

    def get(self) -> PikeConfig:
        # Reload only when a YAML file has been edited, added or removed.
        stamp = tuple((p.name, p.stat().st_mtime_ns) for p in sorted(self.folder.glob("*.yaml")))
        if stamp != self._stamp:
            self._config = PikeConfig(
                materials=self._load("materials.yaml", MaterialsFile).materials,
                production=self._load("production.yaml", ProductionFile),
                extras=self._load("extras.yaml", ExtrasFile),
                commercial=self._load("commercial.yaml", CommercialFile),
                rules=self._load("rules.yaml", RulesFile),
            )
            self._stamp = stamp
        return self._config

    def _load(self, name: str, model: type[BaseModel]):
        try:
            data = yaml.safe_load((self.folder / name).read_text(encoding="utf-8"))
            return model.model_validate(data)
        except (OSError, yaml.YAMLError, ValidationError) as e:
            raise ConfigError(f"{name}: {e}") from e
