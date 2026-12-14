from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, Field, ValidationError, ValidationInfo, field_validator

Positive = Annotated[Decimal, Field(gt=0)]
NotNegative = Annotated[Decimal, Field(ge=0)]  # setup fees can be £0


class ConfigError(Exception):
    pass


class Material(BaseModel):
    code: str
    name: str
    price_per_m2: Positive
    handling_factor: Positive
    colours: list[str]


class MaterialsFile(BaseModel):
    materials: list[Material]


class ProductionFile(BaseModel):
    machine_rate_per_hour: Positive
    labour_rate_per_hour: Positive
    setup_minutes_per_distinct_swatch: Positive
    cutting_seconds_per_swatch: Positive
    finishing_seconds_per_swatch: Positive
    assembly_minutes_per_book: Positive
    quality_check_minutes_per_book: Positive
    sorting_minutes_per_extra_material: Positive


class Cover(BaseModel):
    name: str
    setup: NotNegative
    per_book: Positive


class Labels(BaseModel):
    name: str
    setup: NotNegative
    per_swatch: Positive


class ExtrasFile(BaseModel):
    covers: list[Cover]
    labels: Labels


class CommercialFile(BaseModel):
    margin_percent: Annotated[Decimal, Field(ge=0, lt=100)]
    rush_surcharge_percent: NotNegative
    standard_lead_time_days: int
    minimum_lead_time_days: int
    quote_valid_days: int
    shipping: dict[str, Positive]

    @field_validator("minimum_lead_time_days")
    @classmethod
    def _not_longer_than_standard(cls, days: int, info: ValidationInfo) -> int:
        if days > info.data.get("standard_lead_time_days", days):
            raise ValueError("can't be longer than standard_lead_time_days")
        return days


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
        except ValidationError as e:
            error = e.errors()[0]
            field = ".".join(str(part) for part in error["loc"])
            raise ConfigError(f"{name}: {field}: {error['msg']}") from e
        except (OSError, yaml.YAMLError) as e:
            raise ConfigError(f"{name}: {e}") from e
